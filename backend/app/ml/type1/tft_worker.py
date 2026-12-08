"""
Persistent Type 1 TFT inference worker executed inside the isolated
`.venv_type1_tft` environment (PyTorch Forecasting + Lightning).
Loads `best-tft.ckpt` once on startup and processes JSON requests over stdin/stdout.
"""
import copy
import datetime
import json
import math
import os
import sys
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import torch
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
DEFAULT_TFT_PATH = os.path.join(ARTIFACTS_DIR, "best-tft.ckpt")


def load_tft_bundle(artifact_path: str = DEFAULT_TFT_PATH):
    ckpt = torch.load(artifact_path, map_location="cpu", weights_only=False)
    hp = ckpt.get("hyper_parameters", {})
    dp = hp.get("dataset_parameters") or ckpt.get("dataset_parameters")
    model = TemporalFusionTransformer.load_from_checkpoint(artifact_path, map_location="cpu")
    model.eval()

    enc_len = int(dp.get("max_encoder_length", 96)) if isinstance(dp, dict) else 96
    pred_len = int(dp.get("max_prediction_length", 4)) if isinstance(dp, dict) else 4

    default_pid = "user_1"
    if isinstance(dp, dict):
        encoders = dp.get("categorical_encoders") or {}
        for enc_key in ("participant_id", "__group_id__participant_id"):
            enc = encoders.get(enc_key)
            if enc is not None and hasattr(enc, "classes_") and len(enc.classes_) > 0:
                default_pid = str(list(enc.classes_.keys())[0])
                break

    return model, dp, enc_len, pred_len, default_pid


def _cyclical_time_features(ts: datetime.datetime):
    hour_frac = ts.hour + ts.minute / 60.0 + ts.second / 3600.0
    day_frac = float(ts.weekday())
    return {
        "hour_sin": math.sin(2.0 * math.pi * hour_frac / 24.0),
        "hour_cos": math.cos(2.0 * math.pi * hour_frac / 24.0),
        "day_sin": math.sin(2.0 * math.pi * day_frac / 7.0),
        "day_cos": math.cos(2.0 * math.pi * day_frac / 7.0),
    }


def run_inference(model, dp, enc_len: int, pred_len: int, default_pid: str, req: dict) -> dict:
    history = req.get("history", [])
    timestamps_iso = req.get("timestamps") or []

    duration_hours = req.get("duration_hours")
    min_enc = 8 if duration_hours == 2 else 4
    max_enc = 24 if duration_hours == 2 else (12 if duration_hours == 1 else 24)

    if len(history) < min_enc:
        return {
            "status": "unavailable",
            "reason": f"Insufficient history for Type 1 TFT: need at least {min_enc} readings, got {len(history)}.",
            "predictions": [],
        }

    enc_vals = [float(v) for v in history[-max_enc:]]
    actual_enc_len = len(enc_vals)
    for v in enc_vals:
        if not math.isfinite(v) or v < 20.0 or v > 600.0:
            return {"status": "unavailable", "reason": f"Invalid glucose value: {v}", "predictions": []}

    # Build timestamps for encoder + 4 decoder steps (15-min intervals)
    now = datetime.datetime.now(datetime.timezone.utc)
    enc_times: list[datetime.datetime] = []
    if len(timestamps_iso) >= actual_enc_len:
        for s in timestamps_iso[-actual_enc_len:]:
            try:
                dt = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=datetime.timezone.utc)
                enc_times.append(dt)
            except Exception:
                enc_times = []
                break

    if len(enc_times) != actual_enc_len:
        enc_times = [now - datetime.timedelta(minutes=15 * (actual_enc_len - 1 - i)) for i in range(actual_enc_len)]

    last_ts = enc_times[-1]
    dec_times = [last_ts + datetime.timedelta(minutes=15 * (i + 1)) for i in range(pred_len)]
    all_times = enc_times + dec_times
    all_vals = enc_vals + [enc_vals[-1]] * pred_len

    cyc = [_cyclical_time_features(t) for t in all_times]
    total_len = actual_enc_len + pred_len

    df = pd.DataFrame(
        {
            "participant_id": [default_pid] * total_len,
            "time_idx": list(range(total_len)),
            "cgm_mg_dl": all_vals,
            "hour_sin": [c["hour_sin"] for c in cyc],
            "hour_cos": [c["hour_cos"] for c in cyc],
            "day_sin": [c["day_sin"] for c in cyc],
            "day_cos": [c["day_cos"] for c in cyc],
        }
    )

    dp_run = copy.deepcopy(dp)
    if isinstance(dp_run, dict):
        dp_run["min_encoder_length"] = actual_enc_len
        dp_run["max_encoder_length"] = actual_enc_len

    ds = TimeSeriesDataSet.from_parameters(dp_run, df, predict=True, stop_randomization=True)
    loader = ds.to_dataloader(train=False, batch_size=1, num_workers=0)

    with torch.no_grad():
        batch_x, _ = next(iter(loader))
        out = model(batch_x)
        q_tensor = out["prediction"][0].detach().cpu().numpy()  # (pred_len, 7)

    # Test RMSE per horizon from tft_evaluation_metrics.csv
    horizon_rmse = [14.48, 20.04, 26.16, 32.16]
    predictions = []
    horizon_minutes = int(req.get("horizon_minutes", 60))
    n_outputs = q_tensor.shape[1] if q_tensor.ndim == 2 else 1
    for idx in range(q_tensor.shape[0]):
        mins = (idx + 1) * 15
        if mins > horizon_minutes:
            continue
        if n_outputs >= 6:
            q10 = float(q_tensor[idx, 1])
            q50 = float(q_tensor[idx, 3])
            q90 = float(q_tensor[idx, 5])
        else:
            q50 = float(q_tensor[idx, 0] if q_tensor.ndim == 2 else q_tensor[idx])
            rmse = horizon_rmse[idx] if idx < len(horizon_rmse) else 25.0
            q10 = max(40.0, q50 - rmse)
            q90 = min(400.0, q50 + rmse)
        if not (math.isfinite(q10) and math.isfinite(q50) and math.isfinite(q90)):
            return {"status": "unavailable", "reason": "Non-finite TFT output generated.", "predictions": []}
        predictions.append(
            {
                "minutes": mins,
                "value": round(q50, 1),
                "lower": round(min(q10, q50), 1),
                "upper": round(max(q90, q50), 1),
            }
        )

    return {
        "status": "available",
        "reason": None,
        "model_name": "type1_tft",
        "encoder_override": {
            "trained_encoder_length": enc_len,
            "actual_encoder_length": actual_enc_len,
        },
        "predictions": predictions,
    }


def main():
    artifact_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TFT_PATH
    try:
        model, dp, enc_len, pred_len, default_pid = load_tft_bundle(artifact_path)
        sys.stdout.write(json.dumps({"ready": True, "encoder_length": enc_len, "prediction_length": pred_len}) + "\n")
        sys.stdout.flush()
    except Exception as exc:
        sys.stdout.write(json.dumps({"ready": False, "error": f"{type(exc).__name__}: {exc}"}) + "\n")
        sys.stdout.flush()
        sys.exit(1)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            res = run_inference(model, dp, enc_len, pred_len, default_pid, req)
        except Exception as exc:
            res = {"status": "unavailable", "reason": f"{type(exc).__name__}: {exc}", "predictions": []}
        sys.stdout.write(json.dumps(res) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
