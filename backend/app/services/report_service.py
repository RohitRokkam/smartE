import csv
from datetime import datetime, timezone
import io
import json
from typing import Any, Dict
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models import Organization, Recommendation, Report
from app.services.analytics_service import (
    detect_anomalies_ml,
    forecast_consumption_ml,
    get_dashboard_summary,
    get_organization_analytics,
    get_time_series_monitoring,
)


def build_report_payload(db: Session, organization_id: int, report_type: str, period_label: str | None = None) -> Dict[str, Any]:
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    summary = get_dashboard_summary(db, organization_id)
    forecast = forecast_consumption_ml(db, organization_id)
    anomalies = detect_anomalies_ml(db, organization_id)
    org_breakdown = get_organization_analytics(db, organization_id)
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.organization_id == organization_id)
        .order_by(Recommendation.id.desc())
        .limit(5)
        .all()
    )

    granularity = report_type if report_type in ("daily", "weekly", "monthly", "yearly") else "monthly"
    monitoring = get_time_series_monitoring(db, organization_id, granularity=granularity)

    label = period_label or datetime.now(timezone.utc).strftime("%Y-%m")
    return {
        "organization_name": org.name if org else "Organization",
        "organization_type": org.org_type if org else "household",
        "report_type": report_type,
        "period_label": label,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_source": summary["data_source"]["label"],
        "metrics": {
            "daily_usage_kwh": summary["daily_usage_kwh"],
            "weekly_usage_kwh": summary["weekly_usage_kwh"],
            "monthly_usage_kwh": summary["monthly_usage_kwh"],
            "estimated_bill": summary["estimated_bill"],
            "currency": summary["currency"],
            "carbon_emissions_kg": summary["carbon_emissions_kg"],
            "efficiency_score": summary["efficiency_score"],
            "predicted_next_month_kwh": forecast["predicted_monthly_kwh"],
            "predicted_next_month_bill": forecast["predicted_monthly_bill"],
            "anomaly_count": anomalies["anomaly_count"],
        },
        "top_appliances": summary["top_appliances"],
        "departments": org_breakdown["departments"],
        "buildings": org_breakdown["buildings"],
        "series": monitoring["series"][-15:],
        "recommendations": [
            {
                "title": r.title,
                "priority": r.priority,
                "estimated_monthly_kwh_savings": r.estimated_monthly_kwh_savings,
                "estimated_monthly_cost_savings": r.estimated_monthly_cost_savings,
            }
            for r in recs
        ],
    }


def create_report_record(
    db: Session,
    organization_id: int,
    user_id: int,
    report_type: str,
    period_label: str | None = None,
) -> Report:
    payload = build_report_payload(db, organization_id, report_type, period_label)
    title = f"{report_type.capitalize()} Energy Report — {payload['period_label']}"
    report = Report(
        organization_id=organization_id,
        created_by_user_id=user_id,
        report_type=report_type,
        title=title,
        period_label=payload["period_label"],
        summary_json=json.dumps(payload),
        file_format="json",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def export_report_csv(report: Report) -> bytes:
    data = json.loads(report.summary_json)
    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow(["Smart Energy Management System - Report Export"])
    writer.writerow(["Title", report.title])
    writer.writerow(["Organization", data.get("organization_name", "")])
    writer.writerow(["Report Type", report.report_type])
    writer.writerow(["Period", report.period_label])
    writer.writerow(["Data Source", data.get("data_source", "Simulated IoT Telemetry")])
    writer.writerow(["Generated At", data.get("generated_at", "")])
    writer.writerow([])

    writer.writerow(["Key Metrics", "Value"])
    for k, v in data.get("metrics", {}).items():
        writer.writerow([k, v])
    writer.writerow([])

    writer.writerow(["Appliance Name", "Category", "Power (W)", "Hours/Day", "Monthly kWh", "Monthly Cost"])
    for app in data.get("top_appliances", []):
        writer.writerow([
            app.get("name"),
            app.get("category"),
            app.get("rated_power_watts"),
            app.get("daily_operating_hours"),
            app.get("estimated_monthly_kwh"),
            app.get("estimated_monthly_cost"),
        ])

    if data.get("departments"):
        writer.writerow([])
        writer.writerow(["Department", "Monthly kWh", "Budget kWh", "Utilization %", "Estimated Cost"])
        for dept in data["departments"]:
            writer.writerow([
                dept.get("name"),
                dept.get("monthly_kwh"),
                dept.get("budget_kwh"),
                dept.get("utilization_percent"),
                dept.get("estimated_cost"),
            ])

    return buf.getvalue().encode("utf-8")


def export_report_pdf(report: Report) -> bytes:
    data = json.loads(report.summary_json)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=report.title)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"<b>{report.title}</b>", styles["Title"]))
    elements.append(
        Paragraph(
            f"Organization: <b>{data.get('organization_name', '')}</b> | "
            f"Type: {report.report_type.upper()} | Source: {data.get('data_source', '')}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    metrics = data.get("metrics", {})
    currency = metrics.get("currency", "INR")
    metric_rows = [
        ["Metric", "Value"],
        ["Monthly Consumption", f"{metrics.get('monthly_usage_kwh', 0)} kWh"],
        ["Weekly Consumption", f"{metrics.get('weekly_usage_kwh', 0)} kWh"],
        ["Daily Consumption", f"{metrics.get('daily_usage_kwh', 0)} kWh"],
        ["Estimated Bill", f"{currency} {metrics.get('estimated_bill', 0)}"],
        ["Predicted Next Month", f"{metrics.get('predicted_next_month_kwh', 0)} kWh ({currency} {metrics.get('predicted_next_month_bill', 0)})"],
        ["Carbon Emissions", f"{metrics.get('carbon_emissions_kg', 0)} kg CO2e"],
        ["Efficiency Score", f"{metrics.get('efficiency_score', 0)} / 100"],
        ["Detected Anomalies", str(metrics.get("anomaly_count", 0))],
    ]
    t = Table(metric_rows, colWidths=[220, 260])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(t)
    elements.append(Spacer(1, 16))

    top_apps = data.get("top_appliances", [])
    if top_apps:
        elements.append(Paragraph("<b>Top Consuming Appliances</b>", styles["Heading2"]))
        app_rows = [["Appliance", "Category", "Rated (W)", "Monthly kWh", "Est. Cost"]]
        for a in top_apps:
            app_rows.append([
                str(a.get("name", ""))[:28],
                str(a.get("category", "")),
                str(a.get("rated_power_watts", 0)),
                str(a.get("estimated_monthly_kwh", 0)),
                f"{currency} {a.get('estimated_monthly_cost', 0)}",
            ])
        at = Table(app_rows, colWidths=[150, 100, 70, 85, 75])
        at.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D9488")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(at)
        elements.append(Spacer(1, 14))

    recs = data.get("recommendations", [])
    if recs:
        elements.append(Paragraph("<b>Energy Saving Recommendations</b>", styles["Heading2"]))
        for r in recs:
            elements.append(
                Paragraph(
                    f"• [{r.get('priority', 'medium').upper()}] <b>{r.get('title', '')}</b> "
                    f"(Est. savings: {r.get('estimated_monthly_kwh_savings', 0)} kWh / {currency} {r.get('estimated_monthly_cost_savings', 0)} per month)",
                    styles["Normal"],
                )
            )

    doc.build(elements)
    return buf.getvalue()
