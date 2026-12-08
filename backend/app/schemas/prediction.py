from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel


class ModelPredictionPoint(BaseModel):
    minutes: int
    timestamp: Optional[str] = None
    value: float
    lower: Optional[float] = None
    upper: Optional[float] = None


class ModelPredictionBranch(BaseModel):
    status: str  # available | unavailable
    reason: Optional[str] = None
    model_name: Optional[str] = None
    predictions: List[ModelPredictionPoint] = []


class EnsembleBranch(BaseModel):
    status: str  # available | not_configured | unavailable
    reason: Optional[str] = None
    predictions: List[ModelPredictionPoint] = []


class PredictionSequenceRequest(BaseModel):
    horizon_minutes: int = 60
    history: Optional[List[float]] = None
    duration_hours: Optional[int] = None


class UnifiedPredictionResponse(BaseModel):
    diabetes_type: str
    prediction_status: str  # available | partial | unavailable | no_model_assigned
    active_model: Optional[str] = None
    unit: str = "mg/dL"
    current_glucose: Optional[float] = None
    trend: str = "stable"
    models: Dict[str, ModelPredictionBranch]
    ensemble: EnsembleBranch
    generated_at: datetime
    prediction_horizon_minutes: int
    disclaimer: str
    data_validation: Dict[str, Any]
