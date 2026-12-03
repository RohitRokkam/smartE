from typing import List
from sqlalchemy.orm import Session

from app.models import Alert, Notification, Organization, OrganizationMember
from app.services.analytics_service import detect_anomalies_ml, get_dashboard_summary


def _notify_org_members(db: Session, organization_id: int, alert: Alert) -> None:
    members = db.query(OrganizationMember).filter(OrganizationMember.organization_id == organization_id).all()
    for m in members:
        db.add(
            Notification(
                organization_id=organization_id,
                user_id=m.user_id,
                alert_id=alert.id,
                title=alert.title,
                body=alert.message,
                channel="in_app",
            )
        )


def evaluate_and_trigger_alerts(db: Session, organization_id: int) -> List[Alert]:
    """Scan organization metrics, ML anomalies, and budgets to generate real alerts & notifications."""
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if not org:
        return []

    summary = get_dashboard_summary(db, organization_id)
    anomaly_report = detect_anomalies_ml(db, organization_id)

    created_alerts: List[Alert] = []

    # 1. Budget threshold check
    if summary["monthly_usage_kwh"] > org.monthly_budget_kwh:
        existing = (
            db.query(Alert)
            .filter(
                Alert.organization_id == organization_id,
                Alert.alert_type == "budget_exceeded",
                Alert.is_resolved.is_(False),
            )
            .first()
        )
        if not existing:
            alert = Alert(
                organization_id=organization_id,
                alert_type="budget_exceeded",
                severity="critical",
                title="Monthly Energy Budget Exceeded",
                message=(
                    f"Monthly usage ({summary['monthly_usage_kwh']} kWh) exceeded configured "
                    f"budget ({org.monthly_budget_kwh} kWh)."
                ),
                metric_value=summary["monthly_usage_kwh"],
                threshold_value=org.monthly_budget_kwh,
            )
            db.add(alert)
            db.flush()
            _notify_org_members(db, organization_id, alert)
            created_alerts.append(alert)

    # 2. High estimated bill check
    if summary["estimated_bill"] > org.monthly_budget_cost:
        existing_bill_alert = (
            db.query(Alert)
            .filter(
                Alert.organization_id == organization_id,
                Alert.alert_type == "high_bill",
                Alert.is_resolved.is_(False),
            )
            .first()
        )
        if not existing_bill_alert:
            alert = Alert(
                organization_id=organization_id,
                alert_type="high_bill",
                severity="warning",
                title="Estimated Electricity Bill Above Budget",
                message=(
                    f"Projected bill ({summary['currency']} {summary['estimated_bill']}) exceeds "
                    f"monthly target ({summary['currency']} {org.monthly_budget_cost})."
                ),
                metric_value=summary["estimated_bill"],
                threshold_value=org.monthly_budget_cost,
            )
            db.add(alert)
            db.flush()
            _notify_org_members(db, organization_id, alert)
            created_alerts.append(alert)

    # 3. ML anomaly alerts (top 1 unresolved)
    if anomaly_report["anomalies"]:
        top_anom = anomaly_report["anomalies"][0]
        existing_anom = (
            db.query(Alert)
            .filter(
                Alert.organization_id == organization_id,
                Alert.alert_type == "anomaly",
                Alert.is_resolved.is_(False),
            )
            .first()
        )
        if not existing_anom:
            alert = Alert(
                organization_id=organization_id,
                appliance_id=top_anom.get("appliance_id"),
                alert_type="anomaly",
                severity=top_anom.get("severity", "warning"),
                title=f"Abnormal Usage Spike: {top_anom.get('appliance_name', 'Facility Load')}",
                message=top_anom["reason"],
                metric_value=top_anom["power_kw"],
                threshold_value=top_anom["baseline_mean_kw"],
            )
            db.add(alert)
            db.flush()
            _notify_org_members(db, organization_id, alert)
            created_alerts.append(alert)

    db.commit()
    for a in created_alerts:
        db.refresh(a)
    return created_alerts
