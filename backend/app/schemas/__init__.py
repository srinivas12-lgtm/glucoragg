from datetime import datetime
from typing import List, Optional, Any, Dict, Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator

ALLOWED_DIABETES_TYPES = ("type_1", "type_2", "other", "unknown")


def normalize_diabetes_type(val: Optional[str]) -> str:
    if not val:
        return "unknown"
    low = val.strip().lower().replace(" ", "_")
    mapping = {
        "type_1": "type_1",
        "type1": "type_1",
        "type_2": "type_2",
        "type2": "type_2",
        "other": "other",
        "unknown": "unknown",
        "not_sure": "unknown",
    }
    return mapping.get(low, val)

# --- Auth Schemas ---
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: Optional[str] = "Alex"
    diabetes_type: Optional[str] = "type_1"

    @field_validator("diabetes_type")
    @classmethod
    def validate_register_diabetes_type(cls, v: Optional[str]) -> str:
        if not v:
            return "type_1"
        norm = normalize_diabetes_type(v)
        if norm not in ALLOWED_DIABETES_TYPES:
            raise ValueError(f"diabetes_type must be one of {ALLOWED_DIABETES_TYPES}")
        return norm

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class TokenRefreshRequest(BaseModel):
    refresh_token: str

class UserOut(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Profile Schemas ---
class ProfileOut(BaseModel):
    id: int
    user_id: int
    name: str
    age: int
    weight: float
    height: float
    diabetes_type: str
    timezone: str
    bio: str
    avatar_type: str
    model_config = ConfigDict(from_attributes=True)

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    diabetes_type: Optional[str] = None
    timezone: Optional[str] = None
    bio: Optional[str] = None

    @field_validator("diabetes_type")
    @classmethod
    def validate_diabetes_type(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if v not in ALLOWED_DIABETES_TYPES:
            raise ValueError(f"diabetes_type must be one of {ALLOWED_DIABETES_TYPES}")
        return v


class DiabetesTypeUpdate(BaseModel):
    diabetes_type: Literal["type_1", "type_2", "other", "unknown"]


class DiabetesTypeOut(BaseModel):
    diabetes_type: Literal["type_1", "type_2", "other", "unknown"]

# --- Device Schemas ---
class DeviceConnectRequest(BaseModel):
    provider: str  # Dexcom, FreeStyle Libre, Other (via xDrip)
    device_name: Optional[str] = "CGM Sensor"
    serial_number: Optional[str] = "GLUCO-SN-998"

class DeviceOut(BaseModel):
    id: int
    provider: str
    device_name: str
    serial_number: Optional[str] = None
    is_connected: bool
    battery_level: int
    last_sync_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

# --- Glucose Schemas ---
ALLOWED_GLUCOSE_CONTEXTS = ("fasting", "before_meal", "after_meal", "bedtime", "other")


class GlucoseReadingCreate(BaseModel):
    value: float
    unit: str = "mg/dL"
    trend: Optional[str] = "stable"
    timestamp: Optional[datetime] = None
    source: Optional[str] = "manual"
    notes: Optional[str] = None
    context: Optional[str] = None
    allow_duplicate: bool = False

    @field_validator("value")
    @classmethod
    def validate_value(cls, v: float) -> float:
        import math
        if v is None or not math.isfinite(float(v)):
            raise ValueError("Glucose value must be a finite number.")
        if v < 20.0 or v > 600.0:
            raise ValueError("Glucose value must be between 20 and 600 mg/dL.")
        return float(v)

    @field_validator("context")
    @classmethod
    def validate_context(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if v not in ALLOWED_GLUCOSE_CONTEXTS:
            raise ValueError(f"context must be one of {ALLOWED_GLUCOSE_CONTEXTS}")
        return v


class GlucoseReadingUpdate(BaseModel):
    value: Optional[float] = None
    timestamp: Optional[datetime] = None
    notes: Optional[str] = None
    context: Optional[str] = None

    @field_validator("value")
    @classmethod
    def validate_value(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return v
        import math
        if not math.isfinite(float(v)):
            raise ValueError("Glucose value must be a finite number.")
        if v < 20.0 or v > 600.0:
            raise ValueError("Glucose value must be between 20 and 600 mg/dL.")
        return float(v)

    @field_validator("context")
    @classmethod
    def validate_context(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if v not in ALLOWED_GLUCOSE_CONTEXTS:
            raise ValueError(f"context must be one of {ALLOWED_GLUCOSE_CONTEXTS}")
        return v


class GlucoseReadingOut(BaseModel):
    id: int
    value: float
    unit: str
    timestamp: datetime
    trend: str
    status: str
    source: str
    notes: Optional[str] = None
    context: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class GlucoseCurrentOut(BaseModel):
    value: float
    unit: str = "mg/dL"
    trend: str = "stable"
    timestamp: datetime
    status: str = "in_range"
    delta_last_reading: float = 0.0
    device_connected: bool = True
    last_reading_minutes_ago: int = 0

class GlucoseStatsOut(BaseModel):
    average: float
    in_range_percentage: float
    high_percentage: float
    low_percentage: float
    readings_count: int
    min_value: float
    max_value: float
    estimated_a1c: float

# --- Forecast Schemas ---
class PredictionPoint(BaseModel):
    minutes: int
    value: float
    lower: float
    upper: float

class ForecastResponse(BaseModel):
    current: float
    unit: str = "mg/dL"
    horizon: int
    model_type: str = "tft_inspired"
    confidence_level: float = 0.95
    summary: str
    predictions: List[PredictionPoint]

class ForecastRequest(BaseModel):
    horizon_minutes: Optional[int] = 60

# --- Alert Schemas ---
class AlertOut(BaseModel):
    id: int
    type: str  # predicted_high, predicted_low, high, low, back_in_range
    title: str
    message: str
    value: Optional[float] = None
    predicted_value: Optional[float] = None
    horizon_minutes: Optional[int] = None
    is_read: bool
    timestamp: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Insight Schemas ---
class InsightOut(BaseModel):
    id: int
    title: str
    description: str
    category: str  # meal, activity, sleep, daily, trend
    severity: str  # info, warning, success
    delta_value: Optional[float] = None
    timestamp: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Log Schemas ---
class MealCreate(BaseModel):
    name: str
    portion: Optional[str] = "1 serving"
    carbohydrates: Optional[float] = 0.0
    calories: Optional[float] = 0.0
    timestamp: Optional[datetime] = None
    photo_url: Optional[str] = None
    notes: Optional[str] = None

class MealOut(BaseModel):
    id: int
    name: str
    portion: str
    carbohydrates: float
    calories: float
    timestamp: datetime
    photo_url: Optional[str] = None
    notes: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class ActivityCreate(BaseModel):
    type: str
    duration_minutes: int = 30
    intensity: Optional[str] = "medium"
    timestamp: Optional[datetime] = None
    calories_burned: Optional[float] = 0.0

class ActivityOut(BaseModel):
    id: int
    type: str
    duration_minutes: int
    intensity: str
    timestamp: datetime
    calories_burned: float
    model_config = ConfigDict(from_attributes=True)

class NoteCreate(BaseModel):
    content: str
    timestamp: Optional[datetime] = None
    tags: Optional[str] = ""

class NoteOut(BaseModel):
    id: int
    content: str
    timestamp: datetime
    tags: str
    model_config = ConfigDict(from_attributes=True)

# --- Coach Schemas ---
class CoachMessageRequest(BaseModel):
    message: str

class CoachMessageResponse(BaseModel):
    message: str
    suggestions: List[str] = []
    disclaimer: str = "Demo information only — not medical advice."

class CoachHistoryItem(BaseModel):
    id: int
    role: str
    content: str
    suggestions: List[str] = []
    timestamp: datetime

# --- Education Schemas ---
class EducationArticleOut(BaseModel):
    id: int
    title: str
    slug: str
    summary: str
    category: str
    read_time_minutes: int
    image_badge: str
    is_featured: bool
    model_config = ConfigDict(from_attributes=True)

class EducationArticleDetail(EducationArticleOut):
    content: str

# --- Settings Schemas ---
class UserSettingsOut(BaseModel):
    unit: str = "mg/dL"
    forecast_horizon: int = 60
    target_low: float = 70.0
    target_high: float = 180.0
    high_alert_threshold: float = 180.0
    low_alert_threshold: float = 70.0
    sound_and_haptics: bool = True
    theme: str = "light"
    language: str = "English"
    model_config = ConfigDict(from_attributes=True)

class UserSettingsUpdate(BaseModel):
    unit: Optional[str] = None
    forecast_horizon: Optional[int] = None
    target_low: Optional[float] = None
    target_high: Optional[float] = None
    high_alert_threshold: Optional[float] = None
    low_alert_threshold: Optional[float] = None
    sound_and_haptics: Optional[bool] = None
    theme: Optional[str] = None
    language: Optional[str] = None

class NotificationPreferencesOut(BaseModel):
    urgent_low_alert: bool = True
    high_alert: bool = True
    predicted_alerts: bool = True
    sound_enabled: bool = True
    haptics_enabled: bool = True
    email_reports: bool = False
    model_config = ConfigDict(from_attributes=True)

class NotificationPreferencesUpdate(BaseModel):
    urgent_low_alert: Optional[bool] = None
    high_alert: Optional[bool] = None
    predicted_alerts: Optional[bool] = None
    sound_enabled: Optional[bool] = None
    haptics_enabled: Optional[bool] = None
    email_reports: Optional[bool] = None

# --- Dashboard Schemas ---
class DashboardResponse(BaseModel):
    current_glucose: float
    unit: str = "mg/dL"
    trend: str
    status: str
    last_reading_time: datetime
    cgm_status: str
    character_state: str  # stable, rising, falling
    character_message: str
    forecast_summary: Dict[str, Any]
    predicted_points: List[PredictionPoint]
    today_stats: GlucoseStatsOut
    recent_alerts: List[AlertOut]
    recent_insights: List[InsightOut]
    recent_meals: List[MealOut]
