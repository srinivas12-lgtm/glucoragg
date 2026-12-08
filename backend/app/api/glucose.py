import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User, GlucoseReading, Device
from app.schemas import (
    GlucoseReadingCreate,
    GlucoseReadingUpdate,
    GlucoseReadingOut,
    GlucoseCurrentOut,
    GlucoseStatsOut,
)
from app.services.auth_service import get_current_user
from app.services.glucose_service import GlucoseService
from app.services.pdf_import_service import PDFImportService

router = APIRouter(prefix="/api/glucose", tags=["Glucose Data"])


class BulkReadingsRequest(BaseModel):
    readings: List[GlucoseReadingCreate]


@router.get("/current", response_model=GlucoseCurrentOut)
def get_current_glucose(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reading = GlucoseService.get_current_reading(current_user.id, db)
    now = datetime.datetime.now(datetime.timezone.utc)

    connected_dev = (
        db.query(Device)
        .filter(Device.user_id == current_user.id, Device.is_connected == True)
        .first()
    )

    if not reading:
        return GlucoseCurrentOut(
            value=0.0,
            unit="mg/dL",
            trend="stable",
            timestamp=now,
            status="in_range",
            delta_last_reading=0.0,
            device_connected=bool(connected_dev),
            last_reading_minutes_ago=0,
        )

    history = GlucoseService.get_history(current_user.id, db, hours=2)
    delta = 0.0
    if len(history) >= 2:
        delta = round(history[-1].value - history[-2].value, 1)

    r_time = reading.timestamp
    if r_time.tzinfo is None:
        r_time = r_time.replace(tzinfo=datetime.timezone.utc)
    mins_ago = max(0, int((now - r_time).total_seconds() / 60))

    return GlucoseCurrentOut(
        value=reading.value,
        unit=reading.unit,
        trend=reading.trend,
        timestamp=reading.timestamp,
        status=reading.status,
        delta_last_reading=delta,
        device_connected=bool(connected_dev),
        last_reading_minutes_ago=mins_ago,
    )


@router.get("/history", response_model=List[GlucoseReadingOut])
def get_glucose_history(
    hours: int = Query(default=24, ge=1, le=720),
    range: Optional[str] = Query(default=None, pattern="^(today|7d|30d|all)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return GlucoseService.get_history(current_user.id, db, hours=hours, range_filter=range)


@router.post("/readings", response_model=GlucoseReadingOut, status_code=status.HTTP_201_CREATED)
def create_glucose_reading(
    reading_in: GlucoseReadingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return GlucoseService.add_reading(current_user.id, reading_in, db)


@router.post("/readings/bulk", response_model=List[GlucoseReadingOut], status_code=status.HTTP_201_CREATED)
def create_bulk_glucose_readings(
    payload: BulkReadingsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved: List[GlucoseReading] = []
    for item in payload.readings:
        saved.append(GlucoseService.add_reading(current_user.id, item, db))
    return saved


@router.patch("/readings/{reading_id}", response_model=GlucoseReadingOut)
def update_glucose_reading(
    reading_id: int,
    update_in: GlucoseReadingUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return GlucoseService.update_reading(current_user.id, reading_id, update_in, db)


@router.delete("/readings/{reading_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_glucose_reading(
    reading_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    GlucoseService.delete_reading(current_user.id, reading_id, db)
    return None


@router.post("/import-pdf")
async def import_glucose_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_bytes = await file.read()
    existing = (
        db.query(GlucoseReading.timestamp)
        .filter(GlucoseReading.user_id == current_user.id)
        .all()
    )
    existing_ts = [row[0] for row in existing if row[0] is not None]
    return PDFImportService.extract_readings_from_pdf(file_bytes, existing_ts)


@router.get("/stats", response_model=GlucoseStatsOut)
def get_glucose_stats(
    hours: int = Query(default=24, ge=1, le=720),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return GlucoseService.get_stats(current_user.id, db, hours=hours)
