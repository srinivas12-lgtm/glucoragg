import datetime
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import GlucoseReading
from app.schemas import GlucoseReadingCreate, GlucoseReadingUpdate, GlucoseStatsOut
from app.services.cgm_service import calculate_trend_and_status
from app.services.alert_service import AlertService


def _ensure_utc(ts: datetime.datetime) -> datetime.datetime:
    if ts.tzinfo is None:
        return ts.replace(tzinfo=datetime.timezone.utc)
    return ts.astimezone(datetime.timezone.utc)


class GlucoseService:
    @staticmethod
    def get_current_reading(user_id: int, db: Session) -> Optional[GlucoseReading]:
        return (
            db.query(GlucoseReading)
            .filter(GlucoseReading.user_id == user_id)
            .order_by(desc(GlucoseReading.timestamp))
            .first()
        )

    @staticmethod
    def get_history(
        user_id: int,
        db: Session,
        hours: int = 24,
        range_filter: Optional[str] = None,
    ) -> List[GlucoseReading]:
        readings = (
            db.query(GlucoseReading)
            .filter(GlucoseReading.user_id == user_id)
            .order_by(GlucoseReading.timestamp.asc())
            .all()
        )

        if range_filter:
            now = datetime.datetime.now(datetime.timezone.utc)
            if range_filter == "today":
                cutoff = now.replace(hour=0, minute=0, second=0, microsecond=0)
                return [r for r in readings if _ensure_utc(r.timestamp) >= cutoff]
            if range_filter == "7d":
                cutoff = now - datetime.timedelta(days=7)
                return [r for r in readings if _ensure_utc(r.timestamp) >= cutoff]
            if range_filter == "30d":
                cutoff = now - datetime.timedelta(days=30)
                return [r for r in readings if _ensure_utc(r.timestamp) >= cutoff]
            if range_filter == "all":
                return readings

        # Default backward-compatible behavior using hours window
        target_count = max(12, int(hours * 12))
        return readings[-target_count:] if len(readings) > target_count else readings

    @staticmethod
    def find_duplicate_timestamp(
        user_id: int,
        ts: datetime.datetime,
        db: Session,
        exclude_id: Optional[int] = None,
    ) -> Optional[GlucoseReading]:
        target_utc = _ensure_utc(ts)
        q = db.query(GlucoseReading).filter(GlucoseReading.user_id == user_id)
        if exclude_id is not None:
            q = q.filter(GlucoseReading.id != exclude_id)
        for existing in q.all():
            if existing.timestamp is not None:
                diff = abs((_ensure_utc(existing.timestamp) - target_utc).total_seconds())
                if diff < 60:
                    return existing
        return None

    @staticmethod
    def add_reading(
        user_id: int,
        reading_in: GlucoseReadingCreate,
        db: Session,
    ) -> GlucoseReading:
        ts = _ensure_utc(reading_in.timestamp) if reading_in.timestamp else datetime.datetime.now(datetime.timezone.utc)

        if not reading_in.allow_duplicate:
            dup = GlucoseService.find_duplicate_timestamp(user_id, ts, db)
            if dup is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"A glucose reading already exists near {ts.isoformat()} ({dup.value} mg/dL). Confirm to save duplicate.",
                )

        prev_reading = GlucoseService.get_current_reading(user_id, db)
        val_mgdl = float(reading_in.value) * 18.018 if reading_in.unit == "mmol/L" else float(reading_in.value)
        prev_val = prev_reading.value if prev_reading else val_mgdl
        trend, status_str = calculate_trend_and_status(val_mgdl, prev_val)

        reading = GlucoseReading(
            user_id=user_id,
            value=round(val_mgdl, 1),
            unit="mg/dL",
            timestamp=ts,
            trend=reading_in.trend if reading_in.trend and reading_in.trend != "stable" else trend,
            status=status_str,
            source=reading_in.source or "manual",
            notes=reading_in.notes,
            context=reading_in.context,
        )
        db.add(reading)
        db.commit()
        db.refresh(reading)
        AlertService.check_and_create_alerts(
            user_id,
            val_mgdl,
            None,
            db,
            prev_val=prev_reading.value if prev_reading else None,
        )
        return reading

    @staticmethod
    def update_reading(
        user_id: int,
        reading_id: int,
        update_in: GlucoseReadingUpdate,
        db: Session,
    ) -> GlucoseReading:
        reading = (
            db.query(GlucoseReading)
            .filter(GlucoseReading.id == reading_id, GlucoseReading.user_id == user_id)
            .first()
        )
        if not reading:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Glucose reading not found.")

        if update_in.value is not None:
            reading.value = round(float(update_in.value), 1)
            _, reading.status = calculate_trend_and_status(reading.value, reading.value)
        if update_in.timestamp is not None:
            reading.timestamp = _ensure_utc(update_in.timestamp)
        if update_in.notes is not None:
            reading.notes = update_in.notes
        if update_in.context is not None:
            reading.context = update_in.context

        db.commit()
        db.refresh(reading)
        return reading

    @staticmethod
    def delete_reading(user_id: int, reading_id: int, db: Session) -> None:
        reading = (
            db.query(GlucoseReading)
            .filter(GlucoseReading.id == reading_id, GlucoseReading.user_id == user_id)
            .first()
        )
        if not reading:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Glucose reading not found.")
        db.delete(reading)
        db.commit()

    @staticmethod
    def get_stats(user_id: int, db: Session, hours: int = 24) -> GlucoseStatsOut:
        readings = GlucoseService.get_history(user_id, db, hours=hours)
        if not readings:
            return GlucoseStatsOut(
                average=128.0,
                in_range_percentage=85.0,
                high_percentage=10.0,
                low_percentage=5.0,
                readings_count=0,
                min_value=85.0,
                max_value=165.0,
                estimated_a1c=6.1,
            )

        values = [r.value for r in readings]
        avg = float(sum(values) / len(values))
        in_range_count = sum(1 for v in values if 70.0 <= v <= 180.0)
        high_count = sum(1 for v in values if v > 180.0)
        low_count = sum(1 for v in values if v < 70.0)
        total = len(values)

        e_a1c = round((avg + 46.7) / 28.7, 1)

        return GlucoseStatsOut(
            average=round(avg, 1),
            in_range_percentage=round((in_range_count / total) * 100.0, 1),
            high_percentage=round((high_count / total) * 100.0, 1),
            low_percentage=round((low_count / total) * 100.0, 1),
            readings_count=total,
            min_value=round(min(values), 1),
            max_value=round(max(values), 1),
            estimated_a1c=e_a1c,
        )
