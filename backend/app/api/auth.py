from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import get_db
from app.models import User, Profile, UserSetting, NotificationPreference
from app.schemas import UserRegister, UserLogin, TokenResponse, TokenRefreshRequest, UserOut, normalize_diabetes_type
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_and_rotate_refresh_token,
    get_current_user,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _is_https_request(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", "")
    return request.url.scheme == "https" or proto == "https" or settings.ENVIRONMENT == "production"


def _set_auth_cookies(response: Response, request: Request, access_token: str, refresh_token: str) -> None:
    is_secure = _is_https_request(request)
    samesite = "none" if is_secure else "lax"
    response.set_cookie(
        key="gluco_access_token",
        value=access_token,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key="gluco_refresh_token",
        value=refresh_token,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
    )


def _clear_auth_cookies(response: Response, request: Request) -> None:
    is_secure = _is_https_request(request)
    samesite = "none" if is_secure else "lax"
    response.delete_cookie("gluco_access_token", path="/", secure=is_secure, samesite=samesite)
    response.delete_cookie("gluco_refresh_token", path="/", secure=is_secure, samesite=samesite)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: UserRegister, request: Request, response: Response, db: Session = Depends(get_db)):
    email_norm = user_in.email.strip().lower()
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    display_name = (user_in.full_name or "").strip() or "Alex"
    user = User(
        email=email_norm,
        hashed_password=hash_password(user_in.password),
        full_name=display_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    dtype = user_in.diabetes_type or "type_1"
    profile = Profile(user_id=user.id, name=display_name, diabetes_type=dtype)
    user_settings = UserSetting(user_id=user.id)
    notifs = NotificationPreference(user_id=user.id)
    db.add_all([profile, user_settings, notifs])
    db.commit()

    access_token = create_access_token({"sub": str(user.id)})
    refresh_token = create_refresh_token(user.id, db)
    _set_auth_cookies(response, request, access_token, refresh_token)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "name": profile.name,
            "diabetes_type": profile.diabetes_type,
        },
    }


@router.post("/login", response_model=TokenResponse)
def login(login_data: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    email_norm = login_data.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user account.",
        )

    access_token = create_access_token({"sub": str(user.id)})
    refresh_token = create_refresh_token(user.id, db)
    _set_auth_cookies(response, request, access_token, refresh_token)

    profile_name = user.profile.name if user.profile else user.full_name or "Alex"
    dtype = normalize_diabetes_type(user.profile.diabetes_type if user.profile else "unknown")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "name": profile_name,
            "diabetes_type": dtype,
        },
    }


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    request: Request,
    response: Response,
    req: Optional[TokenRefreshRequest] = Body(default=None),
    db: Session = Depends(get_db),
):
    raw_refresh = (req.refresh_token if req else None) or request.cookies.get("gluco_refresh_token")
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token.",
        )

    user = verify_and_rotate_refresh_token(raw_refresh, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    new_access_token = create_access_token({"sub": str(user.id)})
    new_refresh_token = create_refresh_token(user.id, db)
    _set_auth_cookies(response, request, new_access_token, new_refresh_token)

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "name": user.profile.name if user.profile else "Alex",
            "diabetes_type": normalize_diabetes_type(user.profile.diabetes_type if user.profile else "unknown"),
        },
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "name": current_user.profile.name if current_user.profile else current_user.full_name,
        "diabetes_type": normalize_diabetes_type(current_user.profile.diabetes_type if current_user.profile else "unknown"),
        "is_active": current_user.is_active,
        "created_at": current_user.created_at,
    }


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for token in current_user.refresh_tokens:
        token.revoked = True
    db.commit()
    _clear_auth_cookies(response, request)
    return {"message": "Successfully logged out."}
