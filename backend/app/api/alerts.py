from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User
from app.schemas import AlertOut
from app.services.auth_service import get_current_user
from app.services.alert_service import AlertService

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

@router.get("", response_model=List[AlertOut])
def get_alerts(
    type: Optional[str] = Query(default=None, description="Filter by category: All, High, Low"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    AlertService.evaluate_from_latest_patient_data(current_user.id, db)
    return AlertService.get_alerts(current_user.id, db, filter_type=type)


@router.post("/evaluate", response_model=List[AlertOut])
def evaluate_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    AlertService.evaluate_from_latest_patient_data(current_user.id, db)
    return AlertService.get_alerts(current_user.id, db)

@router.get("/unread", response_model=List[AlertOut])
def get_unread_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return AlertService.get_unread_alerts(current_user.id, db)

@router.patch("/{alert_id}/read", response_model=AlertOut)
def mark_alert_read(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    alert = AlertService.mark_as_read(alert_id, current_user.id, db)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    return alert
