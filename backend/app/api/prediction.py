from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models import GlucosePrediction, User, Profile
from app.schemas import normalize_diabetes_type
from app.schemas.prediction import UnifiedPredictionResponse, PredictionSequenceRequest
from app.services.auth_service import get_current_user
from app.services.prediction_service import PredictionService
from app.ml.model_registry import model_registry

router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.get("", response_model=UnifiedPredictionResponse)
def get_predictions(
    minutes: int = Query(default=60, ge=15, le=240),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PredictionService.generate_prediction(current_user.id, minutes, db)


@router.post("", response_model=UnifiedPredictionResponse)
def create_prediction(
    req: PredictionSequenceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    horizon = req.horizon_minutes or 60
    return PredictionService.generate_prediction(
        current_user.id,
        horizon,
        db,
        history_override=req.history,
        duration_hours=req.duration_hours,
    )


@router.get("/availability")
def get_model_availability(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    dtype = normalize_diabetes_type(profile.diabetes_type if profile else "unknown")
    return model_registry.get_availability(dtype)


@router.get("/history")
def get_prediction_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(GlucosePrediction)
        .filter(GlucosePrediction.user_id == current_user.id)
        .order_by(desc(GlucosePrediction.generated_at))
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "current_value": r.current_value,
            "horizon_minutes": r.horizon_minutes,
            "model_type": r.model_type,
            "predictions": r.predictions_data,
            "generated_at": r.generated_at.isoformat() if r.generated_at else None,
        }
        for r in rows
    ]
