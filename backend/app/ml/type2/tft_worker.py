"""
Persistent Type 2 Diabetes TFT inference worker executed inside `.venv_type1_tft`
(or in-process when pytorch-forecasting is installed).
Loads `tft-1h-best.ckpt` (min=4, max=12, 6 steps) and `tft-2h-best.ckpt`
(min=8, max=24, 6 steps) once on startup and processes JSON requests over stdin/stdout.
"""
import copy
import datetime
import json
import math
import os
import sys
import warnings

warnings.filterwarnings("ignore")

import pandas as pd
import torch
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
DEFAULT_1H_PATH = os.path.join(ARTIFACTS_DIR, "tft-1h-best.ckpt")
DEFAULT_2H_PATH = os.path.join(ARTIFACTS_DIR, "tft-2h-best.ckpt")


def _first_valid_class(encoders: dict, key: str, fallback: str) -> str:
    enc = encoders.get(key)
    if enc is not None and hasattr(enc, "classes_") and len(enc.classes_) > 0:
        for k in enc.classes_.keys():
            if str(k) != "nan":
                return str(k)
        return str(list(enc.classes_.keys())[0])
    return fallback


def _safe_class(encoders: dict, key: str, candidate: str, fallback: str) -> str:
    enc = encoders.get(key)
    if enc is not None and hasattr(enc, "classes_") and len(enc.classes_) > 0:
        if candidate in enc.classes_:
            return candidate
        return _first_valid_class(encoders, key, fallback)
    return candidate


def _reset_metric_devices_to_cpu(obj) -> None:
    if obj is None:
        return
    if hasattr(obj, "_device"):
        obj._device = torch.device("cpu")
    if isinstance(obj, torch.nn.Module):
        for m in obj.modules():
            if hasattr(m, "_device"):
                m._device = torch.device("cpu")


def _load_single_ckpt(artifact_path: str) -> dict:
    ckpt = torch.load(artifact_path, map_location="cpu", weights_only=False)
    hp = dict(ckpt.get("hyper_parameters", {}))
    dp = hp.get("dataset_parameters") or ckpt.get("dataset_parameters")

    _reset_metric_devices_to_cpu(hp.get("loss"))
    _reset_metric_devices_to_cpu(hp.get("logging_metrics"))

    # Instantiate directly on CPU and load weights so CUDA-saved Metric._device never triggers CUDA init
    model_hp = {k: v for k, v in hp.items() if k != "dataset_parameters"}
    model = TemporalFusionTransformer(**model_hp)
    model.load_state_dict(ckpt["state_dict"], strict=True)
    model.eval()

    encoders = (dp.get("categorical_encoders") or {}) if isinstance(dp, dict) else {}
    pred_len = int(dp.get("max_prediction_length", 6)) if isinstance(dp, dict) else 6
    default_pid = _first_valid_class(encoders, "patient_id", "2000")
    default_gender = _first_valid_class(encoders, "gender_code", "1")
    default_drinker = _first_valid_class(encoders, "drinker", "0")

    return {
        "model": model,
        "dp": dp,
        "encoders": encoders,
        "pred_len": pred_len,
        "default_pid": default_pid,
        "default_gender": default_gender,
        "default_drinker": default_drinker,
    }


def load_type2_tft_bundle(path_1h: str = DEFAULT_1H_PATH, path_2h: str = DEFAULT_2H_PATH) -> dict:
    return {
        "1h": _load_single_ckpt(path_1h),
        "2h": _load_single_ckpt(path_2h),
    }


def run_inference(bundle: dict, req: dict) -> dict:
    history = req.get("history", [])
    timestamps_iso = req.get("timestamps") or []
    static_features = req.get("static_features") or {}
    horizon_minutes = int(req.get("horizon_minutes", 60))
    duration_hours = req.get("duration_hours")

    use_2h = (duration_hours == 2) or (duration_hours is None and horizon_minutes > 60)
    variant_key = "2h" if use_2h else "1h"
    slot = bundle[variant_key]

    min_enc = 8 if use_2h else 4
    max_enc = 24 if use_2h else 12
    step_minutes = 20 if use_2h else 10
    fallback_rmse = 53.08 if use_2h else 36.41

    if len(history) < min_enc:
        return {
            "status": "unavailable",
            "reason": f"Insufficient history for Type 2 TFT ({variant_key}): need at least {min_enc} readings, got {len(history)}.",
            "predictions": [],
        }

    enc_vals = [float(v) for v in history[-max_enc:]]
    actual_enc_len = len(enc_vals)
    for v in enc_vals:
        if not math.isfinite(v) or v < 20.0 or v > 600.0:
            return {"status": "unavailable", "reason": f"Invalid glucose value: {v}", "predictions": []}

    pred_len = slot["pred_len"]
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
        enc_times = [now - datetime.timedelta(minutes=5 * (actual_enc_len - 1 - i)) for i in range(actual_enc_len)]

    last_ts = enc_times[-1]
    dec_times = [last_ts + datetime.timedelta(minutes=step_minutes * (i + 1)) for i in range(pred_len)]
    all_times = enc_times + dec_times
    all_vals = enc_vals + [enc_vals[-1]] * pred_len
    total_len = actual_enc_len + pred_len

    age = float(static_features.get("age", 59.0) or 59.0)
    weight = float(static_features.get("weight", 68.0) or 68.0)
    height_cm = float(static_features.get("height", 170.0) or 170.0)
    height_m = height_cm / 100.0 if height_cm > 3.0 else height_cm
    bmi = weight / max(height_m * height_m, 0.5)

    encoders = slot["encoders"]
    hours_col = [_safe_class(encoders, "hour", str(t.hour), "0") for t in all_times]
    days_col = [_safe_class(encoders, "day_of_week", str(t.weekday()), "0") for t in all_times]

    df = pd.DataFrame(
        {
            "patient_id": [slot["default_pid"]] * total_len,
            "gender_code": [slot["default_gender"]] * total_len,
            "drinker": [slot["default_drinker"]] * total_len,
            "time_idx": list(range(total_len)),
            "age_years": [age] * total_len,
            "height_m": [height_m] * total_len,
            "weight_kg": [weight] * total_len,
            "bmi": [bmi] * total_len,
            "smoking_pack_years": [0.0] * total_len,
            "diabetes_duration_years": [5.0] * total_len,
            "fpg_mgdl": [float(enc_vals[0])] * total_len,
            "hba1c_mmol_mol": [53.0] * total_len,
            "hour": hours_col,
            "day_of_week": days_col,
            "glucose_mgdl": all_vals,
            "cbg_mgdl": all_vals,
            "csii_bolus_iu": [0.0] * total_len,
            "csii_basal_iu_per_h": [0.0] * total_len,
            "insulin_iv_iu": [0.0] * total_len,
        }
    )

    dp_run = copy.deepcopy(slot["dp"])
    if isinstance(dp_run, dict):
        dp_run["min_encoder_length"] = actual_enc_len
        dp_run["max_encoder_length"] = actual_enc_len

    ds = TimeSeriesDataSet.from_parameters(dp_run, df, predict=True, stop_randomization=True)
    loader = ds.to_dataloader(train=False, batch_size=1, num_workers=0)

    with torch.no_grad():
        batch_x, _ = next(iter(loader))
        out = slot["model"](batch_x)
        q_tensor = out["prediction"][0].detach().cpu().numpy()

    predictions = []
    n_outputs = q_tensor.shape[1] if q_tensor.ndim == 2 else 1
    for idx in range(q_tensor.shape[0]):
        mins = (idx + 1) * step_minutes
        if mins > horizon_minutes:
            continue
        if n_outputs >= 6:
            q10 = float(q_tensor[idx, 1])
            q50 = float(q_tensor[idx, 3])
            q90 = float(q_tensor[idx, 5])
        else:
            q50 = float(q_tensor[idx, 0] if q_tensor.ndim == 2 else q_tensor[idx])
            q10 = max(40.0, q50 - fallback_rmse * 0.5)
            q90 = min(400.0, q50 + fallback_rmse * 0.5)

        q10 = max(35.0, min(450.0, q10))
        q50 = max(35.0, min(450.0, q50))
        q90 = max(35.0, min(450.0, q90))
        if not (math.isfinite(q10) and math.isfinite(q50) and math.isfinite(q90)):
            return {"status": "unavailable", "reason": "Non-finite Type 2 TFT output generated.", "predictions": []}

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
        "model_name": f"type2_{variant_key}_tft",
        "model_variant": f"type2_{variant_key}_tft",
        "covariate_mode": "profile_plus_clinical_defaults",
        "predictions": predictions,
    }


def main():
    path_1h = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_1H_PATH
    path_2h = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_2H_PATH
    try:
        bundle = load_type2_tft_bundle(path_1h, path_2h)
        sys.stdout.write(json.dumps({"ready": True}) + "\n")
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
            res = run_inference(bundle, req)
        except Exception as exc:
            res = {"status": "unavailable", "reason": f"{type(exc).__name__}: {exc}", "predictions": []}
        sys.stdout.write(json.dumps(res) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
