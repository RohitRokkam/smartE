from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sqlalchemy.orm import Session

from app.models import (
    Alert,
    Appliance,
    Building,
    ConsumptionRecord,
    Department,
    EnergyReading,
    Organization,
)
from app.services.billing_service import compute_bill_breakdown, get_active_tariff

CARBON_KG_PER_KWH = 0.41


def _readings_dataframe(db: Session, organization_id: int, days: int = 35, department_id: Optional[int] = None) -> pd.DataFrame:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    query = db.query(EnergyReading).filter(
        EnergyReading.organization_id == organization_id,
        EnergyReading.recorded_at >= since,
    )
    if department_id is not None:
        query = query.filter(EnergyReading.department_id == department_id)
    rows = query.order_by(EnergyReading.recorded_at.asc()).all()
    if not rows:
        return pd.DataFrame(
            columns=[
                "id",
                "appliance_id",
                "building_id",
                "department_id",
                "recorded_at",
                "power_kw",
                "energy_kwh",
                "is_peak_hour",
                "is_simulated",
                "source_type",
            ]
        )
    df = pd.DataFrame(
        [
            {
                "id": r.id,
                "appliance_id": r.appliance_id,
                "building_id": r.building_id,
                "department_id": r.department_id,
                "recorded_at": pd.to_datetime(r.recorded_at, utc=True),
                "power_kw": float(r.power_kw),
                "energy_kwh": float(r.energy_kwh),
                "is_peak_hour": bool(r.is_peak_hour),
                "is_simulated": bool(r.is_simulated),
                "source_type": r.source_type,
            }
            for r in rows
        ]
    )
    return df


def compute_appliance_estimates(appliances: List[Appliance], rate_per_kwh: float) -> List[Dict[str, Any]]:
    results = []
    for a in appliances:
        active_kwh_day = (a.rated_power_watts / 1000.0) * a.daily_operating_hours if a.is_active else 0.0
        standby_hours = max(0.0, 24.0 - a.daily_operating_hours)
        standby_kwh_day = (a.standby_watts / 1000.0) * standby_hours if a.is_active else 0.0
        daily_kwh = round(active_kwh_day + standby_kwh_day, 3)
        monthly_kwh = round(daily_kwh * 30.0, 2)
        monthly_cost = round(monthly_kwh * rate_per_kwh, 2)
        results.append(
            {
                "id": a.id,
                "name": a.name,
                "category": a.category,
                "rated_power_watts": a.rated_power_watts,
                "daily_operating_hours": a.daily_operating_hours,
                "efficiency_rating": a.efficiency_rating,
                "standby_watts": a.standby_watts,
                "is_active": a.is_active,
                "estimated_daily_kwh": daily_kwh,
                "estimated_monthly_kwh": monthly_kwh,
                "estimated_monthly_cost": monthly_cost,
            }
        )
    return sorted(results, key=lambda x: x["estimated_monthly_kwh"], reverse=True)


def get_dashboard_summary(db: Session, organization_id: int, department_id: Optional[int] = None) -> Dict[str, Any]:
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    tariff = get_active_tariff(db, organization_id)
    df = _readings_dataframe(db, organization_id, days=35, department_id=department_id)

    now = datetime.now(timezone.utc)
    if df.empty:
        daily_usage = 0.0
        weekly_usage = 0.0
        monthly_usage = 0.0
        current_power_kw = 0.0
        peak_kwh = 0.0
        has_simulated = True
        has_real_sensors = False
        trend_series = []
    else:
        has_simulated = bool(df["is_simulated"].any())
        has_real_sensors = bool((~df["is_simulated"]).any())
        latest_ts = df["recorded_at"].max()
        current_power_kw = round(float(df[df["recorded_at"] == latest_ts]["power_kw"].sum()), 2)

        day_cutoff = now - timedelta(days=1)
        week_cutoff = now - timedelta(days=7)
        month_cutoff = now - timedelta(days=30)

        daily_usage = round(float(df[df["recorded_at"] >= day_cutoff]["energy_kwh"].sum()), 2)
        weekly_usage = round(float(df[df["recorded_at"] >= week_cutoff]["energy_kwh"].sum()), 2)
        monthly_df = df[df["recorded_at"] >= month_cutoff]
        monthly_usage = round(float(monthly_df["energy_kwh"].sum()), 2)
        peak_kwh = round(float(monthly_df[monthly_df["is_peak_hour"]]["energy_kwh"].sum()), 2)

        daily_grouped = (
            monthly_df.assign(date=monthly_df["recorded_at"].dt.strftime("%Y-%m-%d"))
            .groupby("date", as_index=False)
            .agg(total_kwh=("energy_kwh", "sum"), peak_kw=("power_kw", "max"))
            .sort_values("date")
        )
        trend_series = [
            {
                "label": row["date"],
                "kwh": round(float(row["total_kwh"]), 2),
                "peak_kw": round(float(row["peak_kw"]), 2),
                "cost": round(float(row["total_kwh"]) * tariff.rate_per_kwh, 2),
            }
            for _, row in daily_grouped.iterrows()
        ]

    bill_data = compute_bill_breakdown(
        total_kwh=monthly_usage,
        peak_kwh=peak_kwh,
        rate_per_kwh=tariff.rate_per_kwh,
        peak_rate_per_kwh=tariff.peak_rate_per_kwh,
        fixed_monthly_charge=tariff.fixed_monthly_charge,
        additional_charges=tariff.additional_charges,
        tax_percent=tariff.tax_percent,
    )

    appliances_q = db.query(Appliance).filter(Appliance.organization_id == organization_id)
    if department_id is not None:
        appliances_q = appliances_q.filter(Appliance.department_id == department_id)
    appliances = appliances_q.all()
    appliance_breakdown = compute_appliance_estimates(appliances, tariff.rate_per_kwh)

    # Energy efficiency score (0-100): considers budget adherence, A+/A appliance ratio, and peak share
    budget_kwh = org.monthly_budget_kwh if org else 1000.0
    budget_ratio = monthly_usage / max(1.0, budget_kwh)
    peak_share = peak_kwh / max(1.0, monthly_usage)
    efficient_count = sum(1 for a in appliances if a.efficiency_rating in ("A+", "A"))
    eff_ratio = efficient_count / max(1, len(appliances))
    raw_score = 90.0 - max(0.0, (budget_ratio - 0.85) * 40.0) - (peak_share * 22.0) + (eff_ratio * 14.0)
    efficiency_score = int(round(max(25.0, min(99.0, raw_score))))

    # Estimated achievable savings from high-priority actions (~12-18% of monthly cost)
    potential_savings_kwh = round(monthly_usage * 0.14, 2)
    potential_savings_cost = round(bill_data["total_amount"] * 0.14, 2)
    carbon_emissions_kg = round(monthly_usage * CARBON_KG_PER_KWH, 2)

    active_alerts_count = (
        db.query(Alert)
        .filter(Alert.organization_id == organization_id, Alert.is_resolved.is_(False))
        .count()
    )

    return {
        "organization_name": org.name if org else "Workspace",
        "organization_type": org.org_type if org else "household",
        "currency": tariff.currency,
        "current_power_kw": current_power_kw,
        "daily_usage_kwh": daily_usage,
        "weekly_usage_kwh": weekly_usage,
        "monthly_usage_kwh": monthly_usage,
        "total_consumption_kwh": monthly_usage,
        "estimated_bill": bill_data["total_amount"],
        "estimated_savings_kwh": potential_savings_kwh,
        "estimated_savings_cost": potential_savings_cost,
        "carbon_emissions_kg": carbon_emissions_kg,
        "efficiency_score": efficiency_score,
        "monthly_budget_kwh": budget_kwh,
        "budget_utilization_percent": round((monthly_usage / max(1.0, budget_kwh)) * 100.0, 1),
        "active_alerts_count": active_alerts_count,
        "data_source": {
            "has_simulated": has_simulated,
            "has_real_sensors": has_real_sensors,
            "label": "Simulated IoT Telemetry" if has_simulated and not has_real_sensors else ("Hybrid (IoT + Simulated)" if has_simulated and has_real_sensors else "Live Smart Meter"),
        },
        "top_appliances": appliance_breakdown[:5],
        "trend_series": trend_series,
    }


def get_time_series_monitoring(
    db: Session,
    organization_id: int,
    granularity: str = "daily",
    source_filter: str = "all",
    department_id: Optional[int] = None,
) -> Dict[str, Any]:
    days_map = {
        "hourly": 2,
        "daily": 30,
        "weekly": 90,
        "monthly": 365,
        "yearly": 730,
    }
    days = days_map.get(granularity, 30)
    df = _readings_dataframe(db, organization_id, days=days, department_id=department_id)
    tariff = get_active_tariff(db, organization_id)

    if source_filter == "simulated" and not df.empty:
        df = df[df["is_simulated"]]
    elif source_filter == "real" and not df.empty:
        df = df[~df["is_simulated"]]

    if df.empty:
        return {
            "granularity": granularity,
            "series": [],
            "peak_period": None,
            "average_kwh": 0.0,
            "total_kwh": 0.0,
            "simulated_points": 0,
            "real_points": 0,
        }

    fmt_map = {
        "hourly": "%Y-%m-%d %H:00",
        "daily": "%Y-%m-%d",
        "weekly": "%Y-W%W",
        "monthly": "%Y-%m",
        "yearly": "%Y",
    }
    fmt = fmt_map.get(granularity, "%Y-%m-%d")

    grouped = (
        df.assign(bucket=df["recorded_at"].dt.strftime(fmt))
        .groupby("bucket", as_index=False)
        .agg(
            total_kwh=("energy_kwh", "sum"),
            peak_kw=("power_kw", "max"),
            avg_kw=("power_kw", "mean"),
            simulated_count=("is_simulated", "sum"),
            total_count=("id", "count"),
        )
        .sort_values("bucket")
    )

    series = []
    for _, row in grouped.iterrows():
        kwh = round(float(row["total_kwh"]), 2)
        sim_ratio = float(row["simulated_count"]) / max(1, int(row["total_count"]))
        series.append(
            {
                "label": row["bucket"],
                "total_kwh": kwh,
                "peak_kw": round(float(row["peak_kw"]), 2),
                "avg_kw": round(float(row["avg_kw"]), 2),
                "estimated_cost": round(kwh * tariff.rate_per_kwh, 2),
                "is_simulated": sim_ratio >= 0.5,
            }
        )

    peak_item = max(series, key=lambda x: x["total_kwh"]) if series else None
    total_kwh = round(sum(p["total_kwh"] for p in series), 2)
    avg_kwh = round(total_kwh / max(1, len(series)), 2)

    return {
        "granularity": granularity,
        "series": series,
        "peak_period": peak_item,
        "average_kwh": avg_kwh,
        "total_kwh": total_kwh,
        "simulated_points": int(df["is_simulated"].sum()),
        "real_points": int((~df["is_simulated"]).sum()),
    }


def detect_anomalies_ml(db: Session, organization_id: int) -> Dict[str, Any]:
    """Use Scikit-learn IsolationForest + z-score validation to flag unusual readings."""
    df = _readings_dataframe(db, organization_id, days=30)
    if df.empty or len(df) < 10:
        return {"anomalies": [], "anomaly_count": 0, "baseline_mean_kw": 0.0}

    appliances = {
        a.id: a.name
        for a in db.query(Appliance).filter(Appliance.organization_id == organization_id).all()
    }

    hourly = (
        df.groupby("recorded_at", as_index=False)
        .agg(total_kw=("power_kw", "sum"), total_kwh=("energy_kwh", "sum"), is_simulated=("is_simulated", "max"))
        .sort_values("recorded_at")
    )

    values = hourly[["total_kw"]].to_numpy()
    mean_kw = float(np.mean(values))
    std_kw = float(np.std(values)) or 0.1

    iso = IsolationForest(contamination=0.06, random_state=42)
    preds = iso.fit_predict(values)

    anomalies = []
    for idx, row in hourly.iterrows():
        z_score = (float(row["total_kw"]) - mean_kw) / std_kw
        if preds[list(hourly.index).index(idx)] == -1 or z_score >= 2.2:
            ts = row["recorded_at"]
            # Find dominant appliance at that timestamp
            slice_df = df[df["recorded_at"] == ts].sort_values("power_kw", ascending=False)
            top_app_id = int(slice_df.iloc[0]["appliance_id"]) if not slice_df.empty and pd.notna(slice_df.iloc[0]["appliance_id"]) else None
            anomalies.append(
                {
                    "recorded_at": ts.isoformat(),
                    "power_kw": round(float(row["total_kw"]), 2),
                    "baseline_mean_kw": round(mean_kw, 2),
                    "z_score": round(z_score, 2),
                    "appliance_id": top_app_id,
                    "appliance_name": appliances.get(top_app_id, "Aggregate Load"),
                    "severity": "critical" if z_score >= 2.8 else "warning",
                    "is_simulated": bool(row["is_simulated"]),
                    "reason": f"Load spike of {round(float(row['total_kw']), 2)} kW ({round(z_score, 1)}σ above mean {round(mean_kw, 2)} kW).",
                }
            )

    return {
        "anomalies": anomalies[-10:][::-1],
        "anomaly_count": len(anomalies),
        "baseline_mean_kw": round(mean_kw, 2),
    }


def forecast_consumption_ml(db: Session, organization_id: int) -> Dict[str, Any]:
    """Use Scikit-learn LinearRegression on daily totals to forecast next 30 days & uncertainty band."""
    df = _readings_dataframe(db, organization_id, days=35)
    tariff = get_active_tariff(db, organization_id)

    if df.empty:
        return {
            "predicted_monthly_kwh": 0.0,
            "predicted_monthly_bill": 0.0,
            "uncertainty_low_kwh": 0.0,
            "uncertainty_high_kwh": 0.0,
            "confidence_interval_percent": 90,
            "daily_forecast": [],
            "trend_direction": "stable",
        }

    daily = (
        df.assign(day=df["recorded_at"].dt.strftime("%Y-%m-%d"))
        .groupby("day", as_index=False)
        .agg(total_kwh=("energy_kwh", "sum"))
        .sort_values("day")
    )

    y = daily["total_kwh"].to_numpy(dtype=float)
    x = np.arange(len(y)).reshape(-1, 1)

    if len(y) >= 3:
        model = LinearRegression()
        model.fit(x, y)
        y_hat = model.predict(x)
        residuals = y - y_hat
        rmse = float(np.sqrt(np.mean(residuals ** 2)))
        slope = float(model.coef_[0])

        future_x = np.arange(len(y), len(y) + 30).reshape(-1, 1)
        future_preds = np.maximum(1.0, model.predict(future_x))
    else:
        avg_val = float(np.mean(y))
        rmse = avg_val * 0.1
        slope = 0.0
        future_preds = np.full(30, avg_val)

    predicted_monthly_kwh = round(float(np.sum(future_preds)), 2)
    margin_kwh = round(float(1.645 * rmse * np.sqrt(30)), 2)
    low_kwh = round(max(0.0, predicted_monthly_kwh - margin_kwh), 2)
    high_kwh = round(predicted_monthly_kwh + margin_kwh, 2)

    peak_share = float(df["is_peak_hour"].mean()) if not df.empty else 0.3
    bill_est = compute_bill_breakdown(
        total_kwh=predicted_monthly_kwh,
        peak_kwh=predicted_monthly_kwh * peak_share,
        rate_per_kwh=tariff.rate_per_kwh,
        peak_rate_per_kwh=tariff.peak_rate_per_kwh,
        fixed_monthly_charge=tariff.fixed_monthly_charge,
        additional_charges=tariff.additional_charges,
        tax_percent=tariff.tax_percent,
    )

    today = datetime.now(timezone.utc).date()
    daily_forecast = [
        {
            "date": (today + timedelta(days=i + 1)).isoformat(),
            "predicted_kwh": round(float(val), 2),
            "lower_kwh": round(max(0.0, float(val) - 1.645 * rmse), 2),
            "upper_kwh": round(float(val) + 1.645 * rmse, 2),
        }
        for i, val in enumerate(future_preds[:14])
    ]

    trend_direction = "increasing" if slope > 0.25 else ("decreasing" if slope < -0.25 else "stable")

    return {
        "predicted_monthly_kwh": predicted_monthly_kwh,
        "predicted_monthly_bill": bill_est["total_amount"],
        "currency": tariff.currency,
        "uncertainty_low_kwh": low_kwh,
        "uncertainty_high_kwh": high_kwh,
        "uncertainty_margin_kwh": margin_kwh,
        "confidence_interval_percent": 90,
        "trend_direction": trend_direction,
        "daily_slope_kwh": round(slope, 3),
        "daily_forecast": daily_forecast,
    }


def get_organization_analytics(db: Session, organization_id: int) -> Dict[str, Any]:
    """Compare buildings, floors, and departments for commercial/enterprise facilities."""
    buildings = db.query(Building).filter(Building.organization_id == organization_id).all()
    departments = db.query(Department).filter(Department.organization_id == organization_id).all()
    appliances = db.query(Appliance).filter(Appliance.organization_id == organization_id).all()
    tariff = get_active_tariff(db, organization_id)

    b_stats = []
    for b in buildings:
        b_apps = [a for a in appliances if a.building_id == b.id and a.is_active]
        monthly_kwh = round(sum(((a.rated_power_watts / 1000.0) * a.daily_operating_hours * 30.0) for a in b_apps), 2)
        b_stats.append(
            {
                "id": b.id,
                "name": b.name,
                "code": b.code,
                "monthly_kwh": monthly_kwh,
                "budget_kwh": b.energy_budget_kwh,
                "utilization_percent": round((monthly_kwh / max(1.0, b.energy_budget_kwh)) * 100.0, 1),
                "estimated_cost": round(monthly_kwh * tariff.rate_per_kwh, 2),
                "appliance_count": len(b_apps),
            }
        )

    d_stats = []
    for d in departments:
        d_apps = [a for a in appliances if a.department_id == d.id and a.is_active]
        monthly_kwh = round(sum(((a.rated_power_watts / 1000.0) * a.daily_operating_hours * 30.0) for a in d_apps), 2)
        d_stats.append(
            {
                "id": d.id,
                "name": d.name,
                "monthly_kwh": monthly_kwh,
                "budget_kwh": d.monthly_budget_kwh,
                "utilization_percent": round((monthly_kwh / max(1.0, d.monthly_budget_kwh)) * 100.0, 1),
                "estimated_cost": round(monthly_kwh * tariff.rate_per_kwh, 2),
                "appliance_count": len(d_apps),
            }
        )

    return {
        "buildings": sorted(b_stats, key=lambda x: x["monthly_kwh"], reverse=True),
        "departments": sorted(d_stats, key=lambda x: x["monthly_kwh"], reverse=True),
        "currency": tariff.currency,
    }
