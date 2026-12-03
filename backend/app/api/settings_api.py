from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.models import AuditLog, Recommendation
from app.schemas.operations import RecommendationOut
from app.services.deps import AuthContext, get_auth_context, require_roles
from app.services.recommendation_service import refresh_recommendations_for_org

router = APIRouter(prefix="/settings", tags=["Recommendations, Settings & Audit"])
settings = get_settings()


@router.get("/recommendations", response_model=List[RecommendationOut])
def list_recommendations(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.organization_id == ctx.organization_id)
        .order_by(Recommendation.id.desc())
        .all()
    )
    if not recs:
        recs = refresh_recommendations_for_org(db, ctx.organization_id)
    return recs


@router.post("/recommendations/refresh", response_model=List[RecommendationOut])
def regenerate_recommendations(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return refresh_recommendations_for_org(db, ctx.organization_id)


@router.patch("/recommendations/{rec_id}/status", response_model=RecommendationOut)
def update_recommendation_status(
    rec_id: int,
    status: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    if status not in ("active", "implemented", "dismissed"):
        raise HTTPException(status_code=400, detail="Invalid recommendation status")
    rec = (
        db.query(Recommendation)
        .filter(Recommendation.id == rec_id, Recommendation.organization_id == ctx.organization_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    rec.status = status
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/system")
def system_capabilities(ctx: AuthContext = Depends(get_auth_context)):
    return {
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.GROQ_MODEL,
        "llm_configured": bool(settings.GROQ_API_KEY),
        "fallback_mode": "deterministic_multi_agent" if not settings.GROQ_API_KEY else "hybrid_llm",
        "database_dialect": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
    }


@router.get("/audit-logs")
def get_audit_logs(
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if ctx.role_name != "system_admin":
        q = q.filter(AuditLog.organization_id == ctx.organization_id)
    logs = q.order_by(AuditLog.created_at.desc()).limit(50).all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "user_id": l.user_id,
            "organization_id": l.organization_id,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
