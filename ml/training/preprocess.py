import numpy as np
import pandas as pd
from typing import Tuple, List
from ml.training.config import ml_config

class CGMPreprocessor:
    """
    Data preparation pipeline:
    Raw CGM -> Cleaning -> Missing-value handling (linear interpolation / forward fill)
    -> Normalization -> Sliding windows (Lookback 120min -> Forecast 60min) -> Train/Val/Test
    """
    def __init__(self, lookback_steps: int = ml_config.LOOKBACK_STEPS, forecast_steps: int = ml_config.FORECAST_STEPS):
        self.lookback_steps = lookback_steps
        self.forecast_steps = forecast_steps
        self.min_val = ml_config.MIN_GLUCOSE
        self.max_val = ml_config.MAX_GLUCOSE

    def clean_and_resample(self, df: pd.DataFrame, freq: str = "5min") -> pd.DataFrame:
        """Filter unphysiological glucose bounds [30, 500] and resample to uniform grid"""
        df = df.copy()
        df = df.sort_values("timestamp").drop_duplicates(subset=["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Outlier clipping
        df["glucose"] = df["glucose"].clip(lower=30.0, upper=500.0)
        
        # Resample to uniform 5-minute grid
        df = df.resample(freq).mean()
        
        # Causal linear extrapolation without future data leakage (Paper Sec. III-B1)
        df["glucose"] = self.causal_linear_extrapolate(df["glucose"].values)
        df["time_norm"] = (df.index.hour * 60 + df.index.minute) / 1440.0
        
        return df.reset_index()

    @staticmethod
    def causal_linear_extrapolate(series: np.ndarray, min_val: float = 40.0, max_val: float = 400.0) -> np.ndarray:
        """Fill missing CGM gaps using only past readings, clamped to [40, 400] mg/dL."""
        s = series.copy().astype(np.float32)
        valid_idx = np.where(~np.isnan(s))[0]
        if len(valid_idx) == 0:
            return np.full_like(s, 120.0)
        if valid_idx[0] > 0:
            s[:valid_idx[0]] = s[valid_idx[0]]
        last_valid = valid_idx[0]
        prev_valid = valid_idx[0]
        for i in range(valid_idx[0] + 1, len(s)):
            if not np.isnan(s[i]):
                prev_valid, last_valid = last_valid, i
            else:
                slope = (s[last_valid] - s[prev_valid]) / max(1, last_valid - prev_valid)
                s[i] = np.clip(s[last_valid] + slope * (i - last_valid), min_val, max_val)
        return np.clip(s, min_val, max_val)

    def normalize(self, values: np.ndarray) -> np.ndarray:
        """Min-Max normalization to [0, 1] range"""
        return (values - self.min_val) / (self.max_val - self.min_val)

    def denormalize(self, norm_values: np.ndarray) -> np.ndarray:
        """Invert normalization back to mg/dL"""
        return norm_values * (self.max_val - self.min_val) + self.min_val

    def create_sliding_windows(self, series: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Creates (X, y) sliding window pairs:
        X: (N, lookback_steps) -> [t - 120m ... t]
        y: (N, forecast_steps) -> [t + 5m ... t + 60m]
        """
        norm_series = self.normalize(series)
        X, y = [], []
        total_window = self.lookback_steps + self.forecast_steps
        
        for i in range(len(norm_series) - total_window + 1):
            X.append(norm_series[i : i + self.lookback_steps])
            y.append(norm_series[i + self.lookback_steps : i + total_window])
            
        return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)

    def train_val_test_split(self, X: np.ndarray, y: np.ndarray, val_ratio: float = 0.15, test_ratio: float = 0.15):
        """Sequential temporal split avoiding data leakage"""
        n = len(X)
        test_start = int(n * (1.0 - test_ratio))
        val_start = int(test_start * (1.0 - val_ratio / (1.0 - test_ratio)))

        X_train, y_train = X[:val_start], y[:val_start]
        X_val, y_val = X[val_start:test_start], y[val_start:test_start]
        X_test, y_test = X[test_start:], y[test_start:]

        return (X_train, y_train), (X_val, y_val), (X_test, y_test)
