import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models import User, GlucoseReading, Device, Meal
from app.schemas import DashboardResponse, AlertOut, InsightOut, MealOut
from app.services.auth_service import get_current_user
from app.services.glucose_service import GlucoseService
from app.services.forecast_service import ForecastService
from app.services.alert_service import AlertService
from app.services.insight_service import InsightService

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("", response_model=DashboardResponse)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    now = datetime.datetime.now(datetime.timezone.utc)
    
    # 1. Current reading
    reading = GlucoseService.get_current_reading(current_user.id, db)
    current_val = reading.value if reading else 0.0
    trend = reading.trend if reading else "stable"
    status = reading.status if reading else "in_range"
    last_reading_time = reading.timestamp if reading else now

    # 2. CGM device status
    device = db.query(Device).filter(Device.user_id == current_user.id, Device.is_connected == True).first()
    cgm_status = "Connected" if device else "Not connected"

    # 3. Forecast
    forecast = ForecastService.generate_forecast(current_user.id, 60, db)

    # 4. Today statistics
    today_stats = GlucoseService.get_stats(current_user.id, db, hours=24)

    # 5. Alerts
    alerts = AlertService.get_alerts(current_user.id, db)[:3]
    alert_outs = [AlertOut.model_validate(a) for a in alerts]

    # 6. Insights
    insights = InsightService.get_insights(current_user.id, db)[:4]
    insight_outs = [InsightOut.model_validate(i) for i in insights]

    # 7. Recent meals
    meals = db.query(Meal).filter(Meal.user_id == current_user.id).order_by(desc(Meal.timestamp)).limit(4).all()
    meal_outs = [MealOut.model_validate(m) for m in meals]

    # 8. Character state and message (marshmallow character on Dashboard)
    if trend in ["rising", "rising_fast"]:
        char_state = "rising"
        char_msg = "Heads up! Rising gently."
    elif trend in ["falling", "falling_fast"]:
        char_state = "falling"
        char_msg = "Easing down, stay steady."
    else:
        char_state = "stable"
        char_msg = "Right on track! 🔥"

    return DashboardResponse(
        current_glucose=current_val,
        unit="mg/dL",
        trend=trend,
        status=status,
        last_reading_time=last_reading_time,
        cgm_status=cgm_status,
        character_state=char_state,
        character_message=char_msg,
        forecast_summary={
            "summary": forecast.summary,
            "horizon": forecast.horizon,
            "model_type": forecast.model_type
        },
        predicted_points=forecast.predictions,
        today_stats=today_stats,
        recent_alerts=alert_outs,
        recent_insights=insight_outs,
        recent_meals=meal_outs
    )
