from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.analytics_service import (
    detect_anomalies_ml,
    forecast_consumption_ml,
    get_dashboard_summary,
    get_time_series_monitoring,
)
from app.services.deps import AuthContext, get_auth_context
from app.services.recommendation_service import refresh_recommendations_for_org

router = APIRouter(prefix="/analytics", tags=["Energy Analytics & AI Insights"])


@router.get("/dashboard")
def dashboard(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    dept_id = ctx.department_id if ctx.member_role == "company_employee" else None
    return get_dashboard_summary(db, ctx.organization_id, department_id=dept_id)


@router.get("/monitoring")
def monitoring(
    granularity: str = Query(default="daily", pattern="^(hourly|daily|weekly|monthly|yearly)$"),
    source: str = Query(default="all", pattern="^(all|simulated|real)$"),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    dept_id = ctx.department_id if ctx.member_role == "company_employee" else None
    return get_time_series_monitoring(
        db,
        ctx.organization_id,
        granularity=granularity,
        source_filter=source,
        department_id=dept_id,
    )


@router.get("/anomalies")
def anomalies(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return detect_anomalies_ml(db, ctx.organization_id)


@router.get("/forecast")
def forecast(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return forecast_consumption_ml(db, ctx.organization_id)


@router.get("/insights")
def ai_insights(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    summary = get_dashboard_summary(db, ctx.organization_id)
    anomaly_data = detect_anomalies_ml(db, ctx.organization_id)
    forecast_data = forecast_consumption_ml(db, ctx.organization_id)
    recs = refresh_recommendations_for_org(db, ctx.organization_id)
    return {
        "summary": summary,
        "anomalies": anomaly_data,
        "forecast": forecast_data,
        "recommendations": [
            {
                "id": r.id,
                "category": r.category,
                "priority": r.priority,
                "title": r.title,
                "description": r.description,
                "estimated_monthly_kwh_savings": r.estimated_monthly_kwh_savings,
                "estimated_monthly_cost_savings": r.estimated_monthly_cost_savings,
                "status": r.status,
            }
            for r in recs
        ],
    }
