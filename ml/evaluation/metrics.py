import numpy as np
from typing import Dict, Any

def mean_absolute_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))

def root_mean_squared_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))

def mean_absolute_percentage_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)

def glucose_rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Glucose-specific RMSE (gRMSE) from Del Favero et al. / Paper Eq. (11).
    Applies higher penalties to clinically dangerous errors (e.g., missed hypoglycemia or hyperglycemia).
    """
    diff = y_pred - y_true
    penalties = np.ones_like(y_true, dtype=float)
    # Hypoglycemia missed (true < 70, pred > true)
    hypo_miss = (y_true < 70.0) & (y_pred > y_true)
    penalties[hypo_miss] = 1.0 + 1.5 * np.clip((y_pred[hypo_miss] - 70.0) / 110.0, 0.0, 1.0)
    # Hyperglycemia missed (true > 180, pred < true)
    hyper_miss = (y_true > 180.0) & (y_pred < y_true)
    penalties[hyper_miss] = 1.0 + 1.0 * np.clip((180.0 - y_pred[hyper_miss]) / 110.0, 0.0, 1.0)
    return float(np.sqrt(np.mean(penalties * (diff ** 2))))

def clarke_error_grid_analysis(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """
    Evaluates clinical accuracy of blood glucose predictions using Clarke Error Grid principles:
    Zone A: Clinically accurate (within 20% or <70 when true is <70)
    Zone B: Benign errors (outside 20% but wouldn't lead to inappropriate treatment)
    Zone C: Overcorrection errors
    Zone D: Failure to detect dangerous lows or highs
    Zone E: Erroneous treatment
    """
    total = len(y_true)
    if total == 0:
        return {"zone_a": 100.0, "zone_b": 0.0, "zone_c": 0.0, "zone_d": 0.0, "zone_e": 0.0, "zone_a_plus_b": 100.0}

    diff = np.abs(y_true - y_pred)
    perc_diff = diff / np.maximum(y_true, 1.0)

    # Simplified Clarke zone estimation
    zone_a_mask = (perc_diff <= 0.20) | ((y_true < 70) & (y_pred < 70))
    zone_b_mask = (~zone_a_mask) & (perc_diff <= 0.40)
    zone_c_mask = (~zone_a_mask) & (~zone_b_mask) & (y_true >= 180) & (y_pred < 70)
    zone_d_mask = (~zone_a_mask) & (~zone_b_mask) & (~zone_c_mask) & ((y_true < 70) & (y_pred > 180))
    zone_e_mask = (~zone_a_mask) & (~zone_b_mask) & (~zone_c_mask) & (~zone_d_mask)

    za = float(np.sum(zone_a_mask) / total * 100.0)
    zb = float(np.sum(zone_b_mask) / total * 100.0)
    zc = float(np.sum(zone_c_mask) / total * 100.0)
    zd = float(np.sum(zone_d_mask) / total * 100.0)
    ze = float(np.sum(zone_e_mask) / total * 100.0)

    return {
        "zone_a": round(za, 2),
        "zone_b": round(zb, 2),
        "zone_c": round(zc, 2),
        "zone_d": round(zd, 2),
        "zone_e": round(ze, 2),
        "zone_a_plus_b": round(za + zb, 2)
    }

def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Any]:
    return {
        "mae": round(mean_absolute_error(y_true, y_pred), 2),
        "rmse": round(root_mean_squared_error(y_true, y_pred), 2),
        "grmse": round(glucose_rmse(y_true, y_pred), 2),
        "mape": round(mean_absolute_percentage_error(y_true, y_pred), 2),
        "clarke_grid": clarke_error_grid_analysis(y_true, y_pred)
    }
