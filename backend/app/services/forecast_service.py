import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import GlucosePrediction, GlucoseReading, Profile
from app.schemas import ForecastResponse, PredictionPoint
from app.ml.predictors import get_predictor
from app.config import settings

class ForecastService:
    @staticmethod
    def generate_forecast(user_id: int, horizon_minutes: int, db: Session, model_type: Optional[str] = None) -> ForecastResponse:
        model_name = model_type or settings.ML_MODEL_TYPE
        predictor = get_predictor(model_name)
        
        # Fetch last 24 readings (120-minute lookback)
        readings = db.query(GlucoseReading).filter(
            GlucoseReading.user_id == user_id
        ).order_by(desc(GlucoseReading.timestamp)).limit(24).all()
        
        if readings:
            readings_asc = list(reversed(readings))
            history_vals = [r.value for r in readings_asc]
            timestamps = [r.timestamp for r in readings_asc]
            current_val = history_vals[-1]
        else:
            return ForecastResponse(
                current_glucose=0.0,
                horizon=horizon_minutes,
                model_type=model_name,
                summary="No readings yet. Add glucose readings to generate a forecast.",
                predictions=[],
            )
            
        profile = db.query(Profile).filter(Profile.user_id == user_id).first()
        bmi = 23.5
        if profile and profile.weight and profile.height and profile.height > 0:
            bmi = round(profile.weight / ((profile.height / 100.0) ** 2), 1)
        static_features = {
            "age": profile.age if profile else 24,
            "weight": profile.weight if profile else 68.0,
            "bmi": bmi,
            "diabetes_type": profile.diabetes_type if profile else "Type 1",
            "timestamps": timestamps,
        }

        # Predict multi-horizon points
        raw_predictions = predictor.predict(history_vals, horizon_minutes=horizon_minutes, static_features=static_features)
        
        pred_points = [
            PredictionPoint(
                minutes=p["minutes"],
                value=p["value"],
                lower=p["lower"],
                upper=p["upper"]
            )
            for p in raw_predictions
        ]

        # Clinical summary
        end_val = pred_points[-1].value if pred_points else current_val
        delta = end_val - current_val
        if delta > 20:
            summary = "Glucose is expected to rise gradually, but remain within the target range." if end_val <= 180 else "Glucose may approach your upper threshold in 60 minutes."
        elif delta < -20:
            summary = "Glucose is projected to drop gently towards lower range."
        else:
            summary = "Glucose is projected to stay steady within target range."

        # Save to database
        db_pred = GlucosePrediction(
            user_id=user_id,
            current_value=current_val,
            horizon_minutes=horizon_minutes,
            model_type=model_name,
            predictions_data=[p.model_dump() for p in pred_points],
            generated_at=datetime.datetime.now(datetime.timezone.utc)
        )
        db.add(db_pred)
        db.commit()

        return ForecastResponse(
            current=current_val,
            unit="mg/dL",
            horizon=horizon_minutes,
            model_type=f"TFT-Aligned {model_name.capitalize()}",
            confidence_level=0.95,
            summary=summary,
            predictions=pred_points
        )
