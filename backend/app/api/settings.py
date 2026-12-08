from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User, UserSetting, NotificationPreference
from app.schemas import (
    UserSettingsOut, UserSettingsUpdate,
    NotificationPreferencesOut, NotificationPreferencesUpdate
)
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("", response_model=UserSettingsOut)
def get_user_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    settings = current_user.settings
    if not settings:
        settings = UserSetting(user_id=current_user.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings

@router.patch("", response_model=UserSettingsOut)
def update_user_settings(
    update_in: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    settings = current_user.settings
    if not settings:
        settings = UserSetting(user_id=current_user.id)
        db.add(settings)

    for field, val in update_in.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(settings, field, val)

    db.commit()
    db.refresh(settings)
    return settings

@router.get("/notifications", response_model=NotificationPreferencesOut)
def get_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notifs = current_user.notification_preferences
    if not notifs:
        notifs = NotificationPreference(user_id=current_user.id)
        db.add(notifs)
        db.commit()
        db.refresh(notifs)
    return notifs

@router.patch("/notifications", response_model=NotificationPreferencesOut)
def update_notifications(
    update_in: NotificationPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notifs = current_user.notification_preferences
    if not notifs:
        notifs = NotificationPreference(user_id=current_user.id)
        db.add(notifs)

    for field, val in update_in.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(notifs, field, val)

    db.commit()
    db.refresh(notifs)
    return notifs
