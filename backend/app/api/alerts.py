from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Alert
from app.schemas.operations import AlertOut
from app.services.alert_service import evaluate_and_trigger_alerts
from app.services.deps import AuthContext, get_auth_context

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=List[AlertOut])
def list_alerts(
    is_resolved: Optional[bool] = Query(default=None),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    q = db.query(Alert).filter(Alert.organization_id == ctx.organization_id)
    if is_resolved is not None:
        q = q.filter(Alert.is_resolved.is_(is_resolved))
    return q.order_by(Alert.created_at.desc()).all()


@router.post("/evaluate", response_model=List[AlertOut])
def scan_alerts(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return evaluate_and_trigger_alerts(db, ctx.organization_id)


@router.patch("/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(alert_id: int, ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id, Alert.organization_id == ctx.organization_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_resolved = True
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return alert
