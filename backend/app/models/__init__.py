import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    ForeignKey, Text, JSON
)
from sqlalchemy.orm import relationship
from app.database.session import Base

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    devices = relationship("Device", back_populates="user", cascade="all, delete-orphan")
    glucose_readings = relationship("GlucoseReading", back_populates="user", cascade="all, delete-orphan")
    predictions = relationship("GlucosePrediction", back_populates="user", cascade="all, delete-orphan")
    meals = relationship("Meal", back_populates="user", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="user", cascade="all, delete-orphan")
    notes = relationship("Note", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="user", cascade="all, delete-orphan")
    insights = relationship("Insight", back_populates="user", cascade="all, delete-orphan")
    coach_messages = relationship("CoachMessage", back_populates="user", cascade="all, delete-orphan")
    notification_preferences = relationship("NotificationPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    settings = relationship("UserSetting", back_populates="user", uselist=False, cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name = Column(String(100), default="Alex")
    age = Column(Integer, default=24)
    weight = Column(Float, default=68.0)  # kg
    height = Column(Float, default=170.0)  # cm
    diabetes_type = Column(String(50), default="Type 1")
    timezone = Column(String(50), default="UTC")
    bio = Column(String(255), default="Small Steps, Big Progress")
    avatar_type = Column(String(50), default="blue_blob")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="profile")


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(100), nullable=False)  # Dexcom, FreeStyle Libre, Other (via xDrip)
    device_name = Column(String(100), default="CGM Sensor")
    serial_number = Column(String(100), nullable=True)
    is_connected = Column(Boolean, default=False)
    battery_level = Column(Integer, default=95)
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="devices")
    readings = relationship("GlucoseReading", back_populates="device")


class GlucoseReading(Base):
    __tablename__ = "glucose_readings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    value = Column(Float, nullable=False)  # mg/dL
    unit = Column(String(20), default="mg/dL")
    timestamp = Column(DateTime(timezone=True), index=True, default=utc_now)
    trend = Column(String(50), default="stable")  # rising_fast, rising, stable, falling, falling_fast
    status = Column(String(50), default="in_range")  # in_range, high, low
    source = Column(String(50), default="cgm_simulation")  # cgm_simulation, manual, hardware, pdf_import
    notes = Column(Text, nullable=True)
    context = Column(String(50), nullable=True)  # fasting, before_meal, after_meal, bedtime, other
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="glucose_readings")
    device = relationship("Device", back_populates="readings")


class GlucosePrediction(Base):
    __tablename__ = "glucose_predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    current_value = Column(Float, nullable=False)
    horizon_minutes = Column(Integer, default=60)
    model_type = Column(String(50), default="baseline")
    predictions_data = Column(JSON, nullable=False)  # list of {minutes, value, lower, upper}
    generated_at = Column(DateTime(timezone=True), default=utc_now)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="predictions")


class Meal(Base):
    __tablename__ = "meals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    portion = Column(String(100), default="1 serving")
    carbohydrates = Column(Float, default=0.0)  # grams
    calories = Column(Float, default=0.0)
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    photo_url = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="meals")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(100), nullable=False)
    duration_minutes = Column(Integer, default=30)
    intensity = Column(String(50), default="medium")  # low, medium, high
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    calories_burned = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="activities")


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    tags = Column(String(200), default="")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="notes")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)  # predicted_high, predicted_low, high, low, back_in_range
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    value = Column(Float, nullable=True)
    predicted_value = Column(Float, nullable=True)
    horizon_minutes = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False)
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="alerts")


class Insight(Base):
    __tablename__ = "insights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), default="meal")  # meal, activity, sleep, daily, trend
    severity = Column(String(50), default="info")  # info, warning, success
    delta_value = Column(Float, nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="insights")


class CoachMessage(Base):
    __tablename__ = "coach_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    suggestions_data = Column(JSON, default=list)  # list of strings
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="coach_messages")


class EducationContent(Base):
    __tablename__ = "education_content"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, index=True, nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(50), default="Basics")  # Basics, Nutrition, Lifestyle
    read_time_minutes = Column(Integer, default=3)
    image_badge = Column(String(100), default="chart")
    is_featured = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    urgent_low_alert = Column(Boolean, default=True)
    high_alert = Column(Boolean, default=True)
    predicted_alerts = Column(Boolean, default=True)
    sound_enabled = Column(Boolean, default=True)
    haptics_enabled = Column(Boolean, default=True)
    email_reports = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="notification_preferences")


class UserSetting(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    unit = Column(String(20), default="mg/dL")  # mg/dL, mmol/L
    forecast_horizon = Column(Integer, default=60)  # 30, 60
    target_low = Column(Float, default=70.0)
    target_high = Column(Float, default=180.0)
    high_alert_threshold = Column(Float, default=180.0)
    low_alert_threshold = Column(Float, default=70.0)
    sound_and_haptics = Column(Boolean, default=True)
    theme = Column(String(20), default="light")  # light, dark, colorful
    language = Column(String(20), default="English")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="settings")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(500), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="refresh_tokens")
