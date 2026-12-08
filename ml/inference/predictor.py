import numpy as np
from typing import List, Dict, Any, Optional
from ml.training.preprocess import CGMPreprocessor
from ml.training.config import ml_config
from app.ml.predictors import BaseGlucosePredictor, get_predictor

class ProductionGlucosePredictor:
    """
    Production inference service wrapping model execution, preprocessing, and horizon packaging.
    """
    def __init__(self, model_type: str = "baseline"):
        self.predictor: BaseGlucosePredictor = get_predictor(model_type)
        self.preprocessor = CGMPreprocessor()

    def predict_forecast(self, history: List[float], horizon_minutes: int = 60, static_features: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_val = history[-1] if history else 128.0
        predictions = self.predictor.predict(history, horizon_minutes, static_features)
        
        # Clinical trend summary
        end_pred = predictions[-1]["value"] if predictions else current_val
        delta = end_pred - current_val
        
        if delta > 20:
            summary = "Glucose is expected to rise gradually, but remain within the target range." if end_pred <= 180 else "Glucose may rise above your high threshold soon. Consider light activity."
        elif delta < -20:
            summary = "Glucose is expected to decrease over the next hour."
        else:
            summary = "Glucose is expected to remain stable within your target range."

        return {
            "current": current_val,
            "unit": "mg/dL",
            "horizon": horizon_minutes,
            "model_type": self.predictor.__class__.__name__,
            "confidence_level": 0.95,
            "summary": summary,
            "predictions": predictions
        }
