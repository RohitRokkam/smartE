from typing import List
from sqlalchemy.orm import Session

from app.models import Appliance, Organization, Recommendation
from app.services.analytics_service import compute_appliance_estimates, get_dashboard_summary
from app.services.billing_service import get_active_tariff


def refresh_recommendations_for_org(db: Session, organization_id: int) -> List[Recommendation]:
    """Generate personalized, data-backed energy saving recommendations for an organization."""
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    tariff = get_active_tariff(db, organization_id)
    appliances = db.query(Appliance).filter(Appliance.organization_id == organization_id, Appliance.is_active.is_(True)).all()
    summary = get_dashboard_summary(db, organization_id)
    estimates = compute_appliance_estimates(appliances, tariff.rate_per_kwh)

    # Clear previous un-implemented auto recommendations? Keep implemented/dismissed, refresh active ones cleanly
    db.query(Recommendation).filter(
        Recommendation.organization_id == organization_id,
        Recommendation.status == "active",
    ).delete()

    created: List[Recommendation] = []

    # 1. High-consumption appliances (>20% reduction potential via schedule optimization)
    for item in estimates[:2]:
        if item["estimated_monthly_kwh"] >= 35.0:
            kwh_save = round(item["estimated_monthly_kwh"] * 0.15, 2)
            cost_save = round(kwh_save * tariff.rate_per_kwh, 2)
            created.append(
                Recommendation(
                    organization_id=organization_id,
                    appliance_id=item["id"],
                    category="Load Optimization",
                    priority="high",
                    title=f"Optimize operating schedule for {item['name']}",
                    description=(
                        f"{item['name']} ({item['category']}) is among your top loads at "
                        f"{item['estimated_monthly_kwh']} kWh/month. Trimming idle runtime by 15% "
                        f"and shifting away from peak tariff hours saves ~{kwh_save} kWh/month."
                    ),
                    estimated_monthly_kwh_savings=kwh_save,
                    estimated_monthly_cost_savings=cost_save,
                )
            )

    # 2. Inefficient rated appliances (C or D)
    for a in appliances:
        if a.efficiency_rating in ("C", "D"):
            monthly_kwh = (a.rated_power_watts / 1000.0) * a.daily_operating_hours * 30.0
            kwh_save = round(monthly_kwh * 0.25, 2)
            cost_save = round(kwh_save * tariff.rate_per_kwh, 2)
            created.append(
                Recommendation(
                    organization_id=organization_id,
                    appliance_id=a.id,
                    category="Hardware Upgrade",
                    priority="high" if monthly_kwh > 100 else "medium",
                    title=f"Upgrade low-efficiency {a.name} (Rating {a.efficiency_rating})",
                    description=(
                        f"Replacing or retrofitting {a.name} (efficiency grade {a.efficiency_rating}) "
                        f"with an A/A+ equivalent typically cuts draw by ~25%."
                    ),
                    estimated_monthly_kwh_savings=kwh_save,
                    estimated_monthly_cost_savings=cost_save,
                )
            )

    # 3. Standby phantom power check
    standby_monthly_kwh = sum(
        (a.standby_watts / 1000.0) * max(0.0, 24.0 - a.daily_operating_hours) * 30.0 for a in appliances
    )
    if standby_monthly_kwh >= 5.0:
        kwh_save = round(standby_monthly_kwh * 0.8, 2)
        cost_save = round(kwh_save * tariff.rate_per_kwh, 2)
        created.append(
            Recommendation(
                organization_id=organization_id,
                category="Standby Reduction",
                priority="medium",
                title="Eliminate standby (phantom) power draw with smart strips",
                description=(
                    f"Appliances draw ~{round(standby_monthly_kwh, 1)} kWh/month while idle. "
                    "Smart power strips or automated off-hours cutoffs can recover ~80% of this waste."
                ),
                estimated_monthly_kwh_savings=kwh_save,
                estimated_monthly_cost_savings=cost_save,
            )
        )

    # 4. Budget check
    if org and summary["budget_utilization_percent"] > 85.0:
        excess_kwh = max(15.0, round(summary["monthly_usage_kwh"] - org.monthly_budget_kwh * 0.85, 2))
        created.append(
            Recommendation(
                organization_id=organization_id,
                category="Budget Control",
                priority="high",
                title="Curb peak demand to stay within monthly energy budget",
                description=(
                    f"Current monthly consumption is at {summary['budget_utilization_percent']}% of your "
                    f"{org.monthly_budget_kwh} kWh target. Stagger high-wattage loads outside 17:00-21:00."
                ),
                estimated_monthly_kwh_savings=excess_kwh,
                estimated_monthly_cost_savings=round(excess_kwh * tariff.peak_rate_per_kwh, 2),
            )
        )

    if not created:
        created.append(
            Recommendation(
                organization_id=organization_id,
                category="General Efficiency",
                priority="low",
                title="Maintain off-peak scheduling & periodic HVAC filter checks",
                description="Your current appliances are well-balanced. Keep scheduling high-load tasks during off-peak hours.",
                estimated_monthly_kwh_savings=12.0,
                estimated_monthly_cost_savings=round(12.0 * tariff.rate_per_kwh, 2),
            )
        )

    db.add_all(created)
    db.commit()
    for rec in created:
        db.refresh(rec)
    return created
