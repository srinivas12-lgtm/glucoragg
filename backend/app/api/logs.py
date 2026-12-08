import datetime
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models import User, Meal, Activity, Note
from app.schemas import (
    MealCreate, MealOut,
    ActivityCreate, ActivityOut,
    NoteCreate, NoteOut
)
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/logs", tags=["Logging"])

# --- Meals ---
@router.post("/meals", response_model=MealOut, status_code=status.HTTP_201_CREATED)
def log_meal(
    meal_in: MealCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ts = meal_in.timestamp or datetime.datetime.now(datetime.timezone.utc)
    meal = Meal(
        user_id=current_user.id,
        name=meal_in.name,
        portion=meal_in.portion or "1 serving",
        carbohydrates=meal_in.carbohydrates or 0.0,
        calories=meal_in.calories or 0.0,
        timestamp=ts,
        photo_url=meal_in.photo_url,
        notes=meal_in.notes
    )
    db.add(meal)
    db.commit()
    db.refresh(meal)
    return meal

@router.get("/meals", response_model=List[MealOut])
def get_meals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Meal).filter(
        Meal.user_id == current_user.id
    ).order_by(desc(Meal.timestamp)).all()

# --- Activities ---
@router.post("/activities", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def log_activity(
    activity_in: ActivityCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ts = activity_in.timestamp or datetime.datetime.now(datetime.timezone.utc)
    act = Activity(
        user_id=current_user.id,
        type=activity_in.type,
        duration_minutes=activity_in.duration_minutes,
        intensity=activity_in.intensity or "medium",
        timestamp=ts,
        calories_burned=activity_in.calories_burned or 0.0
    )
    db.add(act)
    db.commit()
    db.refresh(act)
    return act

@router.get("/activities", response_model=List[ActivityOut])
def get_activities(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Activity).filter(
        Activity.user_id == current_user.id
    ).order_by(desc(Activity.timestamp)).all()

# --- Notes ---
@router.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def log_note(
    note_in: NoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ts = note_in.timestamp or datetime.datetime.now(datetime.timezone.utc)
    note = Note(
        user_id=current_user.id,
        content=note_in.content,
        timestamp=ts,
        tags=note_in.tags or ""
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note

@router.get("/notes", response_model=List[NoteOut])
def get_notes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Note).filter(
        Note.user_id == current_user.id
    ).order_by(desc(Note.timestamp)).all()
