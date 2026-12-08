import datetime
import math
import os
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
DEFAULT_PREP_PATH = os.path.join(ARTIFACTS_DIR, "t2dm_preprocessing.joblib")
DEFAULT_1HR_PATH = os.path.join(ARTIFACTS_DIR, "type2_1hr_lstm.pt")
DEFAULT_2HR_PATH = os.path.join(ARTIFACTS_DIR, "type2_2hr_lstm.pt")


class Type2LSTMInference:
    """
    Type 2 Diabetes 1-Hour and 2-Hour PyTorch LSTM inference wrapper.
    Loads `t2dm_preprocessing.joblib` (15-feature StandardScaler, train_medians,
    glucose_mean, glucose_std) plus `type2_1hr_lstm.pt` and `type2_2hr_lstm.pt`.
    Enforces min=4/max=12 (1 Hour) and min=8/max=24 (2 Hours).
    """

    MIN_SEQ_1H = 4
    MAX_SEQ_1H = 12
    MIN_SEQ_2H = 8
    MAX_SEQ_2H = 24
    STEP_MINUTES = 5

    def __init__(
        self,
        prep_path: str = DEFAULT_PREP_PATH,
        model_1hr_path: str = DEFAULT_1HR_PATH,
        model_2hr_path: str = DEFAULT_2HR_PATH,
    ):
        self.prep_path = prep_path
        self.model_1hr_path = model_1hr_path
        self.model_2hr_path = model_2hr_path
        self.is_available: bool = False
        self.unavailable_reason: Optional[str] = None

        self._mean: Optional[np.ndarray] = None
        self._scale: Optional[np.ndarray] = None
        self._g_mean: float = 0.0
        self._g_std: float = 1.0
        self._medians: Dict[str, float] = {}
        self._model_1hr: Any = None
        self._model_2hr: Any = None

        self._load()

    def _load(self) -> None:
        for path, label in [
            (self.prep_path, "Type 2 preprocessing"),
            (self.model_1hr_path, "Type 2 1hr LSTM"),
            (self.model_2hr_path, "Type 2 2hr LSTM"),
        ]:
            if not os.path.exists(path):
                self.is_available = False
                self.unavailable_reason = f"{label} artifact not found at {path}"
                return

        try:
            import joblib
            import torch
            import torch.nn as nn

            prep = joblib.load(self.prep_path)
            self._mean = np.asarray(prep["scaler"].mean_, dtype=np.float32)
            self._scale = np.asarray(prep["scaler"].scale_, dtype=np.float32)
            self._g_mean = float(prep["glucose_mean"])
            self._g_std = float(prep["glucose_std"])
            self._medians = {k: float(v) for k, v in prep["train_medians"].items()}

            class _Type2LSTMNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.lstm = nn.LSTM(input_size=15, hidden_size=48, num_layers=2, batch_first=True)
                    self.fc = nn.Sequential(
                        nn.Linear(48, 24),
                        nn.ReLU(),
                        nn.Dropout(0.2),
                        nn.Linear(24, 1),
                    )

                def forward(self, x):
                    out, _ = self.lstm(x)
                    return self.fc(out[:, -1, :])

            m1 = _Type2LSTMNet()
            m1.load_state_dict(torch.load(self.model_1hr_path, map_location="cpu", weights_only=False), strict=True)
            m1.eval()

            m2 = _Type2LSTMNet()
            m2.load_state_dict(torch.load(self.model_2hr_path, map_location="cpu", weights_only=False), strict=True)
            m2.eval()

            self._model_1hr = m1
            self._model_2hr = m2
            self.is_available = True
            self.unavailable_reason = None
        except Exception as exc:
            self.is_available = False
            self.unavailable_reason = f"Failed to load Type 2 LSTM artifacts ({type(exc).__name__}): {exc}"

    def validate_input(
        self,
        history: List[float],
        duration_hours: Optional[int] = None,
    ) -> Tuple[bool, Optional[str]]:
        min_len = self.MIN_SEQ_2H if duration_hours == 2 else self.MIN_SEQ_1H
        if not history or len(history) < min_len:
            return (
                False,
                f"Insufficient historical readings for Type 2 LSTM: need at least {min_len}, got {len(history) if history else 0}.",
            )
        for v in history:
            if v is None or not math.isfinite(float(v)) or float(v) < 20.0 or float(v) > 600.0:
                return False, f"Invalid glucose reading in history: {v}"
        return True, None

    def _build_feature_matrix(
        self,
        vals: List[float],
        times: List[datetime.datetime],
        static_features: Optional[Dict[str, Any]] = None,
    ) -> np.ndarray:
        sf = static_features or {}
        age_years = float(sf.get("age") or self._medians.get("age_years", 59.7))
        height_raw = float(sf.get("height") or 166.0)
        height_m = height_raw / 100.0 if height_raw > 3.0 else height_raw
        weight_kg = float(sf.get("weight") or self._medians.get("weight_kg", 66.7))
        bmi = weight_kg / (height_m ** 2) if height_m > 0 else float(self._medians.get("bmi", 24.3))

        gender_code = float(sf.get("gender_code", self._medians.get("gender_code", 1.0)))
        smoking = float(self._medians.get("smoking_pack_years", 0.0))
        drinker = float(self._medians.get("drinker", 0.0))
        duration_yrs = float(self._medians.get("diabetes_duration_years", 8.9))
        fpg = float(self._medians.get("fpg_mgdl", 156.4))
        hba1c = float(self._medians.get("hba1c_mmol_mol", 69.4))

        rows = []
        for idx, g in enumerate(vals):
            ts = times[idx]
            d1 = (g - vals[idx - 1]) if idx >= 1 else 0.0
            prev_d1 = (vals[idx - 1] - vals[idx - 2]) if idx >= 2 else 0.0
            d2 = (d1 - prev_d1) if idx >= 1 else 0.0
            hf = ts.hour + ts.minute / 60.0 + ts.second / 3600.0
            rows.append(
                [
                    g,
                    d1,
                    d2,
                    math.sin(2.0 * math.pi * hf / 24.0),
                    math.cos(2.0 * math.pi * hf / 24.0),
                    gender_code,
                    age_years,
                    height_m,
                    weight_kg,
                    bmi,
                    smoking,
                    drinker,
                    duration_yrs,
                    fpg,
                    hba1c,
                ]
            )
        return np.asarray(rows, dtype=np.float32)

    def _resample_to_5min(
        self,
        history: List[float],
        target_len: int,
        timestamps: Optional[List[str]] = None,
    ) -> Tuple[List[float], List[datetime.datetime]]:
        """
        Align user-entered readings (which may be 15-min spaced) to the 5-min
        sampling grid expected by `type2_1hr_lstm.pt` (12 steps) and
        `type2_2hr_lstm.pt` (24 steps), so `glucose_diff1` and `glucose_diff2`
        reflect true 5-minute rates of change.
        """
        raw_vals = [float(v) for v in history[-target_len:]]
        now = datetime.datetime.now(datetime.timezone.utc)
        parsed_times: List[datetime.datetime] = []
        if timestamps and len(timestamps) >= len(raw_vals):
            for s in timestamps[-len(raw_vals):]:
                try:
                    dt = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=datetime.timezone.utc)
                    parsed_times.append(dt)
                except Exception:
                    parsed_times = []
                    break

        last_ts = parsed_times[-1] if parsed_times else now
        if len(raw_vals) < target_len:
            x_old = np.linspace(0.0, 1.0, len(raw_vals))
            x_new = np.linspace(0.0, 1.0, target_len)
            vals = [float(v) for v in np.interp(x_new, x_old, raw_vals)]
        else:
            vals = raw_vals

        times = [
            last_ts - datetime.timedelta(minutes=self.STEP_MINUTES * (len(vals) - 1 - i))
            for i in range(len(vals))
        ]
        return vals, times

    def predict(
        self,
        history: List[float],
        horizon_minutes: int = 60,
        timestamps: Optional[List[str]] = None,
        static_features: Optional[Dict[str, Any]] = None,
        duration_hours: Optional[int] = None,
    ) -> Dict[str, Any]:
        if not self.is_available:
            return {
                "status": "unavailable",
                "reason": self.unavailable_reason or "Type 2 LSTM models are unavailable.",
                "predictions": [],
            }

        valid, err = self.validate_input(history, duration_hours=duration_hours)
        if not valid:
            return {"status": "unavailable", "reason": err, "predictions": []}

        import torch

        use_2hr = duration_hours == 2 or (duration_hours is None and (len(history) > self.MAX_SEQ_1H or horizon_minutes > 60))
        target_len = self.MAX_SEQ_2H if use_2hr else self.MAX_SEQ_1H
        model = self._model_2hr if use_2hr else self._model_1hr

        vals, times = self._resample_to_5min(history, target_len, timestamps=timestamps)

        max_horizon = 120 if use_2hr else 60
        horizon = max(15, min(int(horizon_minutes), max_horizon))
        total_steps = horizon // self.STEP_MINUTES
        target_minutes = {15, 30, 45, 60, 75, 90, 105, 120}
        predictions: List[Dict[str, Any]] = []
        prev_mgdl = vals[-1]

        for step in range(1, total_steps + 1):
            x_raw = self._build_feature_matrix(vals, times, static_features=static_features)
            x_scaled = (x_raw - self._mean) / self._scale
            with torch.no_grad():
                y_scaled = float(model(torch.from_numpy(x_scaled).unsqueeze(0))[0, 0])
            next_mgdl = y_scaled * self._g_std + self._g_mean
            if not math.isfinite(next_mgdl):
                return {"status": "unavailable", "reason": "Non-finite value produced by Type 2 LSTM.", "predictions": []}

            delta = max(-25.0, min(25.0, next_mgdl - prev_mgdl))
            next_clamped = max(20.0, min(600.0, prev_mgdl + delta))
            prev_mgdl = next_clamped
            vals = vals[1:] + [next_clamped]
            times = times[1:] + [times[-1] + datetime.timedelta(minutes=self.STEP_MINUTES)]

            mins = step * self.STEP_MINUTES
            if mins in target_minutes and mins <= horizon:
                spread = round(3.0 + 1.2 * math.sqrt(mins), 1)
                val_rounded = round(next_clamped, 1)
                predictions.append(
                    {
                        "minutes": mins,
                        "value": val_rounded,
                        "lower": round(max(20.0, val_rounded - spread), 1),
                        "upper": round(min(600.0, val_rounded + spread), 1),
                    }
                )

        return {
            "status": "available",
            "reason": None,
            "model_name": "type2_2hr_lstm" if use_2hr else "type2_1hr_lstm",
            "model_variant": "type2_2hr_lstm" if use_2hr else "type2_1hr_lstm",
            "predictions": predictions,
        }
