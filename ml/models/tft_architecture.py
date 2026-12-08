import torch
import torch.nn as nn
from typing import Tuple

class GatedResidualNetwork(nn.Module):
    """Gated Residual Network (GRN) component of Temporal Fusion Transformers"""
    def __init__(self, input_dim: int, hidden_dim: int, output_dim: int, dropout: float = 0.1):
        super().__init__()
        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.elu = nn.ELU()
        self.fc2 = nn.Linear(hidden_dim, output_dim)
        self.dropout = nn.Dropout(dropout)
        self.gate = nn.Linear(hidden_dim, output_dim)
        self.sigmoid = nn.Sigmoid()
        self.layer_norm = nn.LayerNorm(output_dim)
        self.skip = nn.Linear(input_dim, output_dim) if input_dim != output_dim else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = self.skip(x)
        h = self.elu(self.fc1(x))
        h = self.dropout(h)
        out = self.fc2(h)
        gate = self.sigmoid(self.gate(h))
        gated = gate * out
        return self.layer_norm(residual + gated)


class TemporalFusionGlucosePredictor(nn.Module):
    """
    Research-aligned PyTorch model architecture inspired by Temporal Fusion Transformer (TFT).
    Processes 120-minute historical sequence (24 steps of 5-min intervals)
    and predicts multi-horizon values for 15m, 30m, 45m, 60m with quantile predictions (q10, q50, q90).
    """
    def __init__(self, lookback_steps: int = 24, forecast_steps: int = 12, hidden_dim: int = 64, num_heads: int = 4, num_quantiles: int = 3):
        super().__init__()
        self.lookback_steps = lookback_steps
        self.forecast_steps = forecast_steps
        self.hidden_dim = hidden_dim
        
        # Temporal encoder
        self.input_embed = nn.Linear(1, hidden_dim)
        self.lstm = nn.LSTM(input_size=hidden_dim, hidden_size=hidden_dim, num_layers=2, batch_first=True)
        
        # Self-attention mechanism
        self.attention = nn.MultiheadAttention(embed_dim=hidden_dim, num_heads=num_heads, batch_first=True)
        
        # Gated post-processing
        self.grn = GatedResidualNetwork(hidden_dim, hidden_dim, hidden_dim)
        
        # Multi-horizon multi-quantile output heads: (forecast_steps, 3 quantiles: 10%, 50%, 90%)
        self.head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, forecast_steps * num_quantiles)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (batch_size, lookback_steps, 1) or (batch_size, lookback_steps)
        if x.dim() == 2:
            x = x.unsqueeze(-1)
            
        emb = self.input_embed(x)
        lstm_out, _ = self.lstm(emb)
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        fused = self.grn(attn_out[:, -1, :])  # take latest representation
        
        out = self.head(fused)  # shape: (batch_size, forecast_steps * 3)
        return out.view(-1, self.forecast_steps, 3)


class GLU(nn.Module):
    """Gated Linear Unit (Paper Eq. 1)."""
    def __init__(self, d_in: int, d_out: int):
        super().__init__()
        self.fc = nn.Linear(d_in, d_out)
        self.gate = nn.Linear(d_in, d_out)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.sigmoid(self.gate(x)) * self.fc(x)


class GRN(nn.Module):
    """Gated Residual Network with optional exogenous context (Paper Eq. 2-3)."""
    def __init__(self, d_in: int, d_hid: int, d_out: int, d_ctx: int = 0, dropout: float = 0.1):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d_hid)
        self.ctx = nn.Linear(d_ctx, d_hid, bias=False) if d_ctx > 0 else None
        self.fc2 = nn.Linear(d_hid, d_hid)
        self.drop = nn.Dropout(dropout)
        self.glu = GLU(d_hid, d_out)
        self.skip = nn.Linear(d_in, d_out) if d_in != d_out else nn.Identity()
        self.ln = nn.LayerNorm(d_out)

    def forward(self, p: torch.Tensor, e: torch.Tensor = None) -> torch.Tensor:
        h = self.fc1(p) + (self.ctx(e) if (self.ctx is not None and e is not None) else 0)
        a = torch.nn.functional.elu(h)
        out = self.glu(self.drop(self.fc2(a)))
        return self.ln(self.skip(p) + out)


class VSN(nn.Module):
    """Variable Selection Network for multi-modal feature weighting (Paper Sec. II-B)."""
    def __init__(self, num_vars: int, d_model: int, d_ctx: int = 0, dropout: float = 0.1):
        super().__init__()
        self.var_embeds = nn.ModuleList([nn.Linear(1, d_model) for _ in range(num_vars)])
        self.var_grns = nn.ModuleList([GRN(d_model, d_model, d_model, dropout=dropout) for _ in range(num_vars)])
        self.weight_grn = GRN(num_vars * d_model, d_model, num_vars, d_ctx=d_ctx, dropout=dropout)

    def forward(self, x: torch.Tensor, ctx: torch.Tensor = None) -> torch.Tensor:
        B, T, V = x.shape
        ctx_t = ctx.unsqueeze(1).expand(-1, T, -1) if ctx is not None else None
        embeds = [self.var_grns[i](self.var_embeds[i](x[:, :, i:i+1])) for i in range(V)]
        flat = torch.cat([self.var_embeds[i](x[:, :, i:i+1]) for i in range(V)], dim=-1)
        weights = torch.softmax(self.weight_grn(flat, ctx_t), dim=-1).unsqueeze(-1)
        stacked = torch.stack(embeds, dim=2)
        return (stacked * weights).sum(dim=2)


class EPSTFT(nn.Module):
    """
    Embedded Population-Specific Temporal Fusion Transformer (Zhu et al., IEEE TBCAS 2024).
    Inputs:
      - past_obs:  (B, 24, 2) [normalized CGM, normalized 24h timestamp]
      - fut_known: (B, 12, 1) [normalized 24h timestamp]
      - static:    (B, 4)     [age/100, gender, bmi/50, diabetes_type (0=T1D, 1=T2D)]
    Output:
      - quantiles: (B, 12, 7) for R = {0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98}
    """
    def __init__(self, static_dim: int = 4, d_model: int = 64, num_heads: int = 4,
                 horizon: int = 12, num_quantiles: int = 7, dropout: float = 0.1):
        super().__init__()
        self.cov_vsn = GRN(static_dim, d_model, d_model, dropout=dropout)
        self.cov_c = GRN(d_model, d_model, d_model, dropout=dropout)
        self.cov_h = GRN(d_model, d_model, d_model, dropout=dropout)
        self.cov_enrich = GRN(d_model, d_model, d_model, dropout=dropout)

        self.enc_vsn = VSN(2, d_model, d_ctx=d_model, dropout=dropout)
        self.dec_vsn = VSN(1, d_model, d_ctx=d_model, dropout=dropout)
        self.enc_lstm = nn.LSTM(d_model, d_model, batch_first=True)
        self.dec_lstm = nn.LSTM(d_model, d_model, batch_first=True)
        self.enc_glu, self.dec_glu = GLU(d_model, d_model), GLU(d_model, d_model)
        self.enc_ln, self.dec_ln = nn.LayerNorm(d_model), nn.LayerNorm(d_model)

        self.enrich_grn = GRN(d_model, d_model, d_model, d_ctx=d_model, dropout=dropout)
        self.mhsa = nn.MultiheadAttention(d_model, num_heads, dropout=dropout, batch_first=True)
        self.attn_glu, self.attn_ln = GLU(d_model, d_model), nn.LayerNorm(d_model)
        self.ff_grn = GRN(d_model, d_model, d_model, dropout=dropout)
        self.out_glu, self.out_ln = GLU(d_model, d_model), nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, num_quantiles)
        self.horizon = horizon

    def forward(self, past_obs: torch.Tensor, fut_known: torch.Tensor, static: torch.Tensor) -> torch.Tensor:
        cs = self.cov_vsn(static)
        h0, c0 = self.cov_h(cs).unsqueeze(0), self.cov_c(cs).unsqueeze(0)
        enc_in = self.enc_vsn(past_obs, cs)
        dec_in = self.dec_vsn(fut_known, cs)

        enc_out, (hn, cn) = self.enc_lstm(enc_in, (h0, c0))
        enc_out = self.enc_ln(enc_in + self.enc_glu(enc_out))
        dec_out, _ = self.dec_lstm(dec_in, (hn, cn))
        dec_out = self.dec_ln(dec_in + self.dec_glu(dec_out))

        temporal = torch.cat([enc_out, dec_out], dim=1)
        ce = self.cov_enrich(cs).unsqueeze(1).expand(-1, temporal.size(1), -1)
        enriched = self.enrich_grn(temporal, ce)

        attn_out, _ = self.mhsa(enriched, enriched, enriched)
        attn_out = self.attn_ln(enriched + self.attn_glu(attn_out))
        ff = self.ff_grn(attn_out)
        out = self.out_ln(temporal + self.out_glu(ff))
        return self.head(out[:, -self.horizon:, :])
