from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import sanitize_text
from app.database.session import get_db
from app.models import User
from app.schemas.auth import UserProfileUpdate, UserResponse
from app.api.auth import _build_user_response
from app.services.deps import AuthContext, get_auth_context, require_roles

router = APIRouter(prefix="/users", tags=["Users"])


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdate,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    user = ctx.user
    if payload.full_name is not None:
        user.full_name = sanitize_text(payload.full_name) or user.full_name
    if payload.phone is not None:
        user.phone = sanitize_text(payload.phone)
    if payload.theme_preference is not None:
        user.theme_preference = payload.theme_preference
    if payload.currency is not None:
        user.currency = sanitize_text(payload.currency) or user.currency
    if payload.timezone_str is not None:
        user.timezone_str = sanitize_text(payload.timezone_str) or user.timezone_str
    if payload.notification_preferences is not None:
        user.notification_preferences = payload.notification_preferences

    db.commit()
    db.refresh(user)
    return _build_user_response(db, user)


@router.get("", response_model=list[UserResponse])
def list_users(
    ctx: AuthContext = Depends(require_roles("system_admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [_build_user_response(db, u) for u in users]


@router.patch("/{user_id}/status")
def toggle_user_status(
    user_id: int,
    is_active: bool,
    ctx: AuthContext = Depends(require_roles("system_admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.is_active = is_active
    db.commit()
    return {"id": target.id, "is_active": target.is_active}
