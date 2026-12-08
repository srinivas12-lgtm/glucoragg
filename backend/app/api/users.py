from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User, Profile
from app.schemas import (
    ProfileOut,
    ProfileUpdate,
    DiabetesTypeOut,
    DiabetesTypeUpdate,
    normalize_diabetes_type,
    ALLOWED_DIABETES_TYPES,
)
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users & Profile"])


def _get_or_create_profile(current_user: User, db: Session) -> Profile:
    profile = current_user.profile
    if not profile:
        profile = Profile(
            user_id=current_user.id,
            name=current_user.full_name or "Alex",
            diabetes_type="unknown",
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/me", response_model=ProfileOut)
def get_user_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_or_create_profile(current_user, db)


@router.patch("/me", response_model=ProfileOut)
def update_user_profile(
    update_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(current_user, db)

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        if value is not None:
            setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return profile


@router.get("/me/diabetes-type", response_model=DiabetesTypeOut)
def get_diabetes_type(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _get_or_create_profile(current_user, db)
    normalized = normalize_diabetes_type(profile.diabetes_type)
    if normalized not in ALLOWED_DIABETES_TYPES:
        normalized = "unknown"
    return DiabetesTypeOut(diabetes_type=normalized)


@router.put("/me/diabetes-type", response_model=DiabetesTypeOut)
def update_diabetes_type(
    payload: DiabetesTypeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(current_user, db)
    profile.diabetes_type = payload.diabetes_type
    db.commit()
    db.refresh(profile)
    return DiabetesTypeOut(diabetes_type=payload.diabetes_type)
