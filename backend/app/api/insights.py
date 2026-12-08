from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User
from app.schemas import InsightOut
from app.services.auth_service import get_current_user
from app.services.insight_service import InsightService

router = APIRouter(prefix="/api/insights", tags=["Insights"])

@router.get("", response_model=List[InsightOut])
def get_insights(
    category: Optional[str] = Query(default=None, description="Trends, Patterns, Lifestyle"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Ensure user has default insights loaded
    InsightService.generate_and_update_insights(current_user.id, db)
    return InsightService.get_insights(current_user.id, db, category=category)
