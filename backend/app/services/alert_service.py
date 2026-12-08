import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models import Alert, GlucoseReading, UserSetting


class AlertService:
    @staticmethod
    def get_alerts(user_id: int, db: Session, filter_type: Optional[str] = None) -> List[Alert]:
        query = db.query(Alert).filter(Alert.user_id == user_id)

        if filter_type:
            f = filter_type.lower()
            if f == "high":
                query = query.filter(Alert.type.in_(["high", "predicted_high"]))
            elif f == "low":
                query = query.filter(Alert.type.in_(["low", "predicted_low"]))
            elif f in ["predicted", "predicted_high", "predicted_low"]:
                query = query.filter(Alert.type.like("predicted%"))

        return query.order_by(desc(Alert.timestamp)).all()

    @staticmethod
    def get_unread_alerts(user_id: int, db: Session) -> List[Alert]:
        return (
            db.query(Alert)
            .filter(Alert.user_id == user_id, Alert.is_read == False)
            .order_by(desc(Alert.timestamp))
            .all()
        )

    @staticmethod
    def mark_as_read(alert_id: int, user_id: int, db: Session) -> Optional[Alert]:
        alert = db.query(Alert).filter(Alert.id == alert_id, Alert.user_id == user_id).first()
        if alert:
            alert.is_read = True
            db.commit()
            db.refresh(alert)
        return alert

    @staticmethod
    def _recent_alert_exists(
        user_id: int,
        alert_type: str,
        now: datetime.datetime,
        db: Session,
        cooldown_minutes: int = 30,
    ) -> bool:
        cutoff = now - datetime.timedelta(minutes=cooldown_minutes)
        recent = (
            db.query(Alert)
            .filter(
                Alert.user_id == user_id,
                Alert.type == alert_type,
                Alert.timestamp >= cutoff,
            )
            .first()
        )
        return recent is not None

    @staticmethod
    def check_and_create_alerts(
        user_id: int,
        current_val: float,
        predicted_val: Optional[float],
        db: Session,
        prev_val: Optional[float] = None,
        horizon_minutes: int = 60,
    ) -> List[Alert]:
        settings = db.query(UserSetting).filter(UserSetting.user_id == user_id).first()
        high_thresh = float(settings.high_alert_threshold) if settings else 180.0
        low_thresh = float(settings.low_alert_threshold) if settings else 70.0

        now = datetime.datetime.now(datetime.timezone.utc)
        created_alerts: List[Alert] = []

        # 1. Current High Glucose
        if current_val > high_thresh:
            if not AlertService._recent_alert_exists(user_id, "high", now, db):
                al = Alert(
                    user_id=user_id,
                    type="high",
                    title="High Glucose Alert",
                    message=f"Your glucose is {round(current_val, 1)} mg/dL, above your {int(high_thresh)} mg/dL threshold.",
                    value=round(current_val, 1),
                    timestamp=now,
                )
                db.add(al)
                created_alerts.append(al)

        # 2. Current Low Glucose
        elif current_val < low_thresh:
            if not AlertService._recent_alert_exists(user_id, "low", now, db):
                al = Alert(
                    user_id=user_id,
                    type="low",
                    title="Low Glucose Alert",
                    message=f"Your glucose dropped to {round(current_val, 1)} mg/dL (below {int(low_thresh)} mg/dL).",
                    value=round(current_val, 1),
                    timestamp=now,
                )
                db.add(al)
                created_alerts.append(al)

        # 3. Back in Range (transitioned from out-of-range prev_val into [low_thresh, high_thresh])
        elif prev_val is not None and (prev_val < low_thresh or prev_val > high_thresh):
            if not AlertService._recent_alert_exists(user_id, "back_in_range", now, db):
                al = Alert(
                    user_id=user_id,
                    type="back_in_range",
                    title="Back in Range",
                    message=f"Your glucose returned to {round(current_val, 1)} mg/dL within your {int(low_thresh)}–{int(high_thresh)} mg/dL target range.",
                    value=round(current_val, 1),
                    timestamp=now,
                )
                db.add(al)
                created_alerts.append(al)

        # 4. Predicted High Glucose
        if predicted_val is not None and predicted_val >= high_thresh:
            if not AlertService._recent_alert_exists(user_id, "predicted_high", now, db):
                al = Alert(
                    user_id=user_id,
                    type="predicted_high",
                    title="Predicted High Glucose",
                    message=f"Your glucose may reach {int(round(predicted_val))} mg/dL in {horizon_minutes} minutes.",
                    value=round(current_val, 1),
                    predicted_value=round(predicted_val, 1),
                    horizon_minutes=horizon_minutes,
                    timestamp=now,
                )
                db.add(al)
                created_alerts.append(al)

        # 5. Predicted Low Glucose
        elif predicted_val is not None and predicted_val < low_thresh:
            if not AlertService._recent_alert_exists(user_id, "predicted_low", now, db):
                al = Alert(
                    user_id=user_id,
                    type="predicted_low",
                    title="Predicted Low Glucose",
                    message=f"Your glucose is projected to dip to {int(round(predicted_val))} mg/dL in {horizon_minutes} minutes.",
                    value=round(current_val, 1),
                    predicted_value=round(predicted_val, 1),
                    horizon_minutes=horizon_minutes,
                    timestamp=now,
                )
                db.add(al)
                created_alerts.append(al)

        if created_alerts:
            db.commit()
            for al in created_alerts:
                db.refresh(al)

        return created_alerts

    @staticmethod
    def evaluate_from_latest_patient_data(user_id: int, db: Session) -> List[Alert]:
        """Evaluate alerts against the patient's two most recent glucose readings."""
        latest = (
            db.query(GlucoseReading)
            .filter(GlucoseReading.user_id == user_id)
            .order_by(desc(GlucoseReading.timestamp))
            .limit(2)
            .all()
        )
        if not latest:
            return []
        current_val = float(latest[0].value)
        prev_val = float(latest[1].value) if len(latest) > 1 else None
        return AlertService.check_and_create_alerts(user_id, current_val, None, db, prev_val=prev_val)
