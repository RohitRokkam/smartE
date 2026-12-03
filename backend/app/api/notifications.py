from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Notification
from app.schemas.operations import NotificationOut
from app.services.deps import AuthContext, get_auth_context

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationOut])
def list_notifications(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return (
        db.query(Notification)
        .filter(
            Notification.organization_id == ctx.organization_id,
            Notification.user_id == ctx.user.id,
        )
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    notif = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.organization_id == ctx.organization_id,
            Notification.user_id == ctx.user.id,
        )
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/read-all")
def mark_all_read(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    db.query(Notification).filter(
        Notification.organization_id == ctx.organization_id,
        Notification.user_id == ctx.user.id,
        Notification.is_read.is_(False),
    ).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read"}
