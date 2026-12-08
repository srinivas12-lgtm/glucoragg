import io
import math
import os
import zipfile
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
DEFAULT_SCALER_PATH = os.path.join(ARTIFACTS_DIR, "glucose_scaler_60_30_10.pkl")
DEFAULT_KERAS_PATH = os.path.join(ARTIFACTS_DIR, "glucorag_lstm_60_30_10.keras")


def _sigmoid(x: np.ndarray) -> np.ndarray:
    x_clip = np.clip(x, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-x_clip))


class Type1LSTMInference:
    """
    Type 1 Diabetes LSTM inference wrapper.
    Loads `glucose_scaler_60_30_10.pkl` (MinMaxScaler on `glucose_mgdl`) and
    `glucorag_lstm_60_30_10.keras` (Sequential: Input(12, 1) -> LSTM(64) -> Dropout(0.2) -> Dense(1))
    directly from the Keras HDF5 weights using h5py + NumPy.
    """

    MIN_SEQUENCE_LENGTH_1H = 4
    MAX_SEQUENCE_LENGTH_1H = 12
    MIN_SEQUENCE_LENGTH_2H = 8
    MAX_SEQUENCE_LENGTH_2H = 24
    REQUIRED_SEQUENCE_LENGTH = 4
    STEP_MINUTES = 5

    def __init__(
        self,
        scaler_path: str = DEFAULT_SCALER_PATH,
        model_path: str = DEFAULT_KERAS_PATH,
    ):
        self.scaler_path = scaler_path
        self.model_path = model_path
        self.scaler: Any = None
        self.is_scaler_loaded: bool = False
        self.is_available: bool = False
        self.unavailable_reason: Optional[str] = None

        # Extracted Keras LSTM(64) + Dense(1) weights
        self._lstm_kernel: Optional[np.ndarray] = None
        self._lstm_rec_kernel: Optional[np.ndarray] = None
        self._lstm_bias: Optional[np.ndarray] = None
        self._dense_kernel: Optional[np.ndarray] = None
        self._dense_bias: Optional[np.ndarray] = None

        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.scaler_path):
            self.unavailable_reason = f"Type 1 LSTM scaler not found at {self.scaler_path}"
            return

        try:
            import joblib
            self.scaler = joblib.load(self.scaler_path)
            self.is_scaler_loaded = True
        except Exception as exc:
            self.is_scaler_loaded = False
            self.unavailable_reason = f"Failed to load Type 1 LSTM scaler ({type(exc).__name__}): {exc}"
            return

        if not os.path.exists(self.model_path):
            self.is_available = False
            self.unavailable_reason = f"Type 1 LSTM model not found at {self.model_path}"
            return

        try:
            import h5py
            with zipfile.ZipFile(self.model_path, "r") as zf:
                h5_bytes = zf.read("model.weights.h5")

            with h5py.File(io.BytesIO(h5_bytes), "r") as hf:
                self._lstm_kernel = np.array(hf["layers/lstm/cell/vars/0"], dtype=np.float32)
                self._lstm_rec_kernel = np.array(hf["layers/lstm/cell/vars/1"], dtype=np.float32)
                self._lstm_bias = np.array(hf["layers/lstm/cell/vars/2"], dtype=np.float32)
                self._dense_kernel = np.array(hf["layers/dense/vars/0"], dtype=np.float32)
                self._dense_bias = np.array(hf["layers/dense/vars/1"], dtype=np.float32)

            self.is_available = True
            self.unavailable_reason = None
        except Exception as exc:
            self.is_available = False
            self.unavailable_reason = f"Failed to load Type 1 LSTM weights ({type(exc).__name__}): {exc}"

    def scale_values(self, values: List[float]) -> np.ndarray:
        if not self.is_scaler_loaded or self.scaler is None:
            raise RuntimeError("Type 1 LSTM MinMaxScaler is not loaded.")
        arr = np.asarray(values, dtype=np.float64)
        # Apply fitted MinMaxScaler parameters directly (X_scaled = X * scale_ + min_)
        return arr * float(self.scaler.scale_[0]) + float(self.scaler.min_[0])

    def inverse_scale_values(self, scaled_values: List[float]) -> np.ndarray:
        if not self.is_scaler_loaded or self.scaler is None:
            raise RuntimeError("Type 1 LSTM MinMaxScaler is not loaded.")
        arr = np.asarray(scaled_values, dtype=np.float64)
        return (arr - float(self.scaler.min_[0])) / float(self.scaler.scale_[0])

    def _forward_one_step(self, seq_scaled: np.ndarray) -> float:
        """Exact Keras 3 LSTM(64, tanh/sigmoid) + Dense(1, linear) forward pass."""
        units = self._lstm_rec_kernel.shape[0]
        h = np.zeros((units,), dtype=np.float32)
        c = np.zeros((units,), dtype=np.float32)

        for t in range(seq_scaled.shape[0]):
            x_t = np.array([seq_scaled[t]], dtype=np.float32)  # shape (1,)
            z = x_t @ self._lstm_kernel + h @ self._lstm_rec_kernel + self._lstm_bias
            i, f, c_bar, o = np.split(z, 4)
            i = _sigmoid(i)
            f = _sigmoid(f)
            c = f * c + i * np.tanh(c_bar)
            o = _sigmoid(o)
            h = o * np.tanh(c)

        out = float((h @ self._dense_kernel + self._dense_bias)[0])
        return out

    def validate_input(
        self,
        history: List[float],
        duration_hours: Optional[int] = None,
    ) -> Tuple[bool, Optional[str]]:
        min_len = self.MIN_SEQUENCE_LENGTH_2H if duration_hours == 2 else self.MIN_SEQUENCE_LENGTH_1H
        if not history or len(history) < min_len:
            return (
                False,
                f"Insufficient historical readings for Type 1 LSTM: need at least {min_len}, got {len(history) if history else 0}.",
            )
        for v in history:
            if v is None or not math.isfinite(float(v)) or float(v) < 20.0 or float(v) > 600.0:
                return False, f"Invalid glucose reading in history: {v}"
        return True, None

    def _prepare_12_step_sequence(self, history: List[float]) -> List[float]:
        """
        Enforce the exact 12-step (60-minute, 5-minute interval) input shape
        required by `glucorag_lstm_60_30_10.keras` ([None, 12, 1]).
        Never pass <12 raw points directly into the LSTM hidden state.
        """
        raw = [float(v) for v in history[-self.MAX_SEQUENCE_LENGTH_1H:]]
        if len(raw) == self.MAX_SEQUENCE_LENGTH_1H:
            return raw
        x_old = np.linspace(0.0, 1.0, len(raw))
        x_new = np.linspace(0.0, 1.0, self.MAX_SEQUENCE_LENGTH_1H)
        return [float(v) for v in np.interp(x_new, x_old, raw)]

    def predict(
        self,
        history: List[float],
        horizon_minutes: int = 60,
        duration_hours: Optional[int] = None,
    ) -> Dict[str, Any]:
        if not self.is_available:
            return {
                "status": "unavailable",
                "reason": self.unavailable_reason or "Type 1 LSTM model is unavailable.",
                "predictions": [],
            }

        valid, err = self.validate_input(history, duration_hours=duration_hours)
        if not valid:
            return {
                "status": "unavailable",
                "reason": err,
                "predictions": [],
            }

        window_mgdl = self._prepare_12_step_sequence(history)
        assert len(window_mgdl) == self.MAX_SEQUENCE_LENGTH_1H
        window_scaled = list(self.scale_values(window_mgdl))

        horizon = max(15, min(int(horizon_minutes), 60))
        total_steps = horizon // self.STEP_MINUTES  # 12 steps for 60 min
        target_minutes = {15, 30, 45, 60}
        predictions: List[Dict[str, Any]] = []
        prev_mgdl = window_mgdl[-1]

        for step in range(1, total_steps + 1):
            next_scaled = self._forward_one_step(np.asarray(window_scaled, dtype=np.float32))
            next_mgdl = float(self.inverse_scale_values([next_scaled])[0])
            if not math.isfinite(next_mgdl):
                return {
                    "status": "unavailable",
                    "reason": "Non-finite value produced by Type 1 LSTM.",
                    "predictions": [],
                }
            # Guard against single-step physiological divergence during autoregressive rollout
            delta = max(-25.0, min(25.0, next_mgdl - prev_mgdl))
            next_mgdl_clamped = max(20.0, min(600.0, prev_mgdl + delta))
            prev_mgdl = next_mgdl_clamped
            window_scaled = window_scaled[1:] + [float(self.scale_values([next_mgdl_clamped])[0])]

            mins = step * self.STEP_MINUTES
            if mins in target_minutes and mins <= horizon:
                spread = round(3.0 + 1.2 * math.sqrt(mins), 1)
                val_rounded = round(next_mgdl_clamped, 1)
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
            "model_name": "type1_lstm",
            "predictions": predictions,
        }
