from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User
from app.schemas import CoachMessageRequest, CoachMessageResponse, CoachHistoryItem
from app.services.auth_service import get_current_user
from app.services.coach_service import coach_service

router = APIRouter(prefix="/api/coach", tags=["AI Gluco Coach"])

@router.post("/message", response_model=CoachMessageResponse)
def send_coach_message(
    req: CoachMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    result = coach_service.process_message(current_user.id, req.message, db)
    return result

@router.get("/history", response_model=List[CoachHistoryItem])
def get_coach_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    history = coach_service.get_history(current_user.id, db)
    return [
        CoachHistoryItem(
            id=msg.id,
            role=msg.role,
            content=msg.content,
            suggestions=msg.suggestions_data or [],
            timestamp=msg.timestamp
        )
        for msg in history
    ]
