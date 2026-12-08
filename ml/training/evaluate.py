import os
import numpy as np
import torch
from ml.models.tft_architecture import EPSTFT, TemporalFusionGlucosePredictor
from ml.training.preprocess import CGMPreprocessor
from ml.training.config import ml_config
from ml.evaluation.metrics import evaluate_predictions

def run_evaluation(model_path: str = "ml/models/eps_tft_checkpoint.pt"):
    print(f"Evaluating Model Performance on Test Horizons (15m, 30m, 60m) using {model_path}...")
    preprocessor = CGMPreprocessor()
    
    # Generate test sequence
    timestamps = 3 * 24 * 12
    time = np.linspace(0, 3 * 24, timestamps)
    series = np.clip(120 + 25 * np.sin(2 * np.pi * time / 24) + np.random.normal(0, 4, timestamps), 65, 230)
    time_norm = ((np.arange(timestamps) * 5) % 1440) / 1440.0
    
    X, y = preprocessor.create_sliding_windows(series)
    _, _, (X_test, y_test) = preprocessor.train_val_test_split(X, y)
    y_test_mgdl = preprocessor.denormalize(y_test)

    if os.path.exists(model_path):
        ckpt = torch.load(model_path, map_location="cpu", weights_only=False)
        cfg = ckpt.get("config", {})
        model = EPSTFT(
            d_model=cfg.get("hidden_dim", ml_config.HIDDEN_DIM),
            num_heads=cfg.get("num_heads", ml_config.NUM_HEADS),
            horizon=cfg.get("forecast_steps", ml_config.FORECAST_STEPS),
            num_quantiles=len(cfg.get("quantiles", [0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98])),
        )
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        mean, std = ckpt.get("mean", 120.0), ckpt.get("std", 30.0)
        x_mgdl = preprocessor.denormalize(X_test)
        x_norm = ((x_mgdl - mean) / std).astype(np.float32)
        t_past = np.tile(time_norm[:ml_config.LOOKBACK_STEPS], (len(x_norm), 1)).astype(np.float32)
        past_obs = torch.from_numpy(np.stack([x_norm, t_past], axis=-1))
        t_fut = np.tile(time_norm[ml_config.LOOKBACK_STEPS:ml_config.LOOKBACK_STEPS + ml_config.FORECAST_STEPS], (len(x_norm), 1))[:, :, None].astype(np.float32)
        fut_known = torch.from_numpy(t_fut)
        static = torch.tensor([[0.24, 0.0, 0.47, 0.0]], dtype=torch.float32).repeat(len(x_norm), 1)
        with torch.no_grad():
            preds = model(past_obs, fut_known, static)
            pred_mgdl = preds[:, :, 3].numpy()
    else:
        print(f"Warning: {model_path} not found. Falling back to legacy checkpoint check.")
        model = TemporalFusionGlucosePredictor(
            lookback_steps=ml_config.LOOKBACK_STEPS,
            forecast_steps=ml_config.FORECAST_STEPS,
            hidden_dim=ml_config.HIDDEN_DIM
        )
        legacy_path = "ml/models/tft_checkpoint.pth"
        if os.path.exists(legacy_path):
            model.load_state_dict(torch.load(legacy_path, map_location="cpu", weights_only=True))
        model.eval()
        with torch.no_grad():
            preds = model(torch.from_numpy(X_test))
            pred_mgdl = preprocessor.denormalize(preds[:, :, 1].numpy())
        
    # Evaluate at 15m (step 3), 30m (step 6), 60m (step 12)
    step_indices = {"15_min": 2, "30_min": 5, "60_min": 11}
    results = {}
    for horizon, idx in step_indices.items():
        metrics = evaluate_predictions(y_test_mgdl[:, idx], pred_mgdl[:, idx])
        results[horizon] = metrics
        print(f"\n--- Metrics for Horizon {horizon} ---")
        print(f"MAE:   {metrics['mae']} mg/dL")
        print(f"RMSE:  {metrics['rmse']} mg/dL")
        print(f"gRMSE: {metrics['grmse']} mg/dL")
        print(f"MAPE:  {metrics['mape']}%")
        print(f"Clarke Error Grid Zone A+B: {metrics['clarke_grid']['zone_a_plus_b']}%")
        
    return results

if __name__ == "__main__":
    run_evaluation()
