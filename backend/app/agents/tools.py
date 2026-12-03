"""Safe, organization-scoped backend tool functions for AI agents.
Never exposes raw SQL execution; all queries are ORM-parameterized and tenant-isolated.
"""

from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models import Alert, Appliance, Bill, Recommendation
from app.services.analytics_service import (
    compute_appliance_estimates,
    detect_anomalies_ml,
    forecast_consumption_ml,
    get_dashboard_summary,
    get_organization_analytics,
    get_time_series_monitoring,
)
from app.services.billing_service import get_active_tariff
from app.services.report_service import create_report_record


def tool_energy_analyst(db: Session, organization_id: int, department_id: Optional[int] = None) -> Dict[str, Any]:
    summary = get_dashboard_summary(db, organization_id, department_id=department_id)
    weekly = get_time_series_monitoring(db, organization_id, granularity="weekly", department_id=department_id)
    appliances_q = db.query(Appliance).filter(Appliance.organization_id == organization_id)
    if department_id is not None:
        appliances_q = appliances_q.filter(Appliance.department_id == department_id)
    tariff = get_active_tariff(db, organization_id)
    top_apps = compute_appliance_estimates(appliances_q.all(), tariff.rate_per_kwh)[:5]

    series = weekly.get("series", [])
    recent_week = series[-1]["total_kwh"] if series else summary["weekly_usage_kwh"]
    prev_week = series[-2]["total_kwh"] if len(series) >= 2 else recent_week
    week_change_pct = round(((recent_week - prev_week) / max(1.0, prev_week)) * 100.0, 1)

    return {
        "daily_usage_kwh": summary["daily_usage_kwh"],
        "weekly_usage_kwh": summary["weekly_usage_kwh"],
        "monthly_usage_kwh": summary["monthly_usage_kwh"],
        "efficiency_score": summary["efficiency_score"],
        "carbon_emissions_kg": summary["carbon_emissions_kg"],
        "week_over_week_change_percent": week_change_pct,
        "top_appliances": top_apps,
        "data_source": summary["data_source"]["label"],
    }


def tool_anomaly_detector(db: Session, organization_id: int) -> Dict[str, Any]:
    ml_result = detect_anomalies_ml(db, organization_id)
    unresolved_alerts = (
        db.query(Alert)
        .filter(Alert.organization_id == organization_id, Alert.is_resolved.is_(False))
        .order_by(Alert.created_at.desc())
        .limit(5)
        .all()
    )
    return {
        "anomaly_count": ml_result["anomaly_count"],
        "baseline_mean_kw": ml_result["baseline_mean_kw"],
        "recent_anomalies": ml_result["anomalies"][:4],
        "active_alerts": [
            {"title": a.title, "severity": a.severity, "message": a.message} for a in unresolved_alerts
        ],
    }


def tool_energy_predictor(db: Session, organization_id: int) -> Dict[str, Any]:
    return forecast_consumption_ml(db, organization_id)


def tool_saving_advisor(db: Session, organization_id: int) -> Dict[str, Any]:
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.organization_id == organization_id, Recommendation.status == "active")
        .order_by(Recommendation.estimated_monthly_cost_savings.desc())
        .limit(5)
        .all()
    )
    tariff = get_active_tariff(db, organization_id)
    total_kwh_save = round(sum(r.estimated_monthly_kwh_savings or 0.0 for r in recs), 2)
    total_cost_save = round(sum(r.estimated_monthly_cost_savings or 0.0 for r in recs), 2)
    return {
        "currency": tariff.currency,
        "total_potential_monthly_kwh_savings": total_kwh_save,
        "total_potential_monthly_cost_savings": total_cost_save,
        "recommendations": [
            {
                "priority": r.priority,
                "category": r.category,
                "title": r.title,
                "description": r.description,
                "kwh_savings": r.estimated_monthly_kwh_savings,
                "cost_savings": r.estimated_monthly_cost_savings,
            }
            for r in recs
        ],
    }


def tool_billing_consultant(db: Session, organization_id: int) -> Dict[str, Any]:
    tariff = get_active_tariff(db, organization_id)
    bills = (
        db.query(Bill)
        .filter(Bill.organization_id == organization_id)
        .order_by(Bill.billing_month.desc(), Bill.id.desc())
        .limit(3)
        .all()
    )
    summary = get_dashboard_summary(db, organization_id)
    latest = bills[0] if bills else None
    previous = bills[1] if len(bills) >= 2 else None
    bill_diff = None
    bill_diff_pct = None
    if latest and previous and previous.total_amount > 0:
        bill_diff = round(latest.total_amount - previous.total_amount, 2)
        bill_diff_pct = round((bill_diff / previous.total_amount) * 100.0, 1)

    return {
        "currency": tariff.currency,
        "tariff_name": tariff.name,
        "base_rate": tariff.rate_per_kwh,
        "peak_rate": tariff.peak_rate_per_kwh,
        "current_estimated_bill": summary["estimated_bill"],
        "latest_bill": {
            "month": latest.billing_month,
            "amount": latest.total_amount,
            "total_kwh": latest.total_kwh,
            "peak_kwh": latest.peak_kwh,
        }
        if latest
        else None,
        "previous_bill": {
            "month": previous.billing_month,
            "amount": previous.total_amount,
            "total_kwh": previous.total_kwh,
        }
        if previous
        else None,
        "bill_change_amount": bill_diff,
        "bill_change_percent": bill_diff_pct,
    }


def tool_company_intelligence(db: Session, organization_id: int) -> Dict[str, Any]:
    return get_organization_analytics(db, organization_id)


def tool_report_generator(db: Session, organization_id: int, user_id: int, report_type: str = "monthly") -> Dict[str, Any]:
    report = create_report_record(db, organization_id, user_id, report_type=report_type)
    return {
        "report_id": report.id,
        "title": report.title,
        "report_type": report.report_type,
        "period_label": report.period_label,
        "export_hint": f"Export available in Reports page (PDF & CSV) for report #{report.id}.",
    }
