from datetime import datetime, timezone
import random
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Appliance, EnergyReading
from app.schemas.energy import EnergyReadingCreate, EnergyReadingOut
from app.services.alert_service import evaluate_and_trigger_alerts
from app.services.deps import AuthContext, get_auth_context

router = APIRouter(prefix="/readings", tags=["Energy Readings & IoT Ingestion"])


@router.get("", response_model=List[EnergyReadingOut])
def list_readings(
    source_type: Optional[str] = Query(default=None),
    is_simulated: Optional[bool] = Query(default=None),
    limit: int = Query(default=60, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    q = db.query(EnergyReading).filter(EnergyReading.organization_id == ctx.organization_id)
    if ctx.member_role == "company_employee" and ctx.department_id is not None:
        q = q.filter(EnergyReading.department_id == ctx.department_id)
    if source_type:
        q = q.filter(EnergyReading.source_type == source_type)
    if is_simulated is not None:
        q = q.filter(EnergyReading.is_simulated.is_(is_simulated))
    return q.order_by(EnergyReading.recorded_at.desc()).offset(offset).limit(limit).all()


@router.post("", response_model=EnergyReadingOut, status_code=201)
def ingest_reading(
    payload: EnergyReadingCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    """Ingest a real smart-meter/MQTT sensor reading or explicit reading into the telemetry pipeline."""
    if payload.appliance_id is not None:
        app = (
            db.query(Appliance)
            .filter(Appliance.id == payload.appliance_id, Appliance.organization_id == ctx.organization_id)
            .first()
        )
        if not app:
            raise HTTPException(status_code=404, detail="Appliance not found in organization")

    ts = payload.recorded_at or datetime.now(timezone.utc)
    is_peak = 17 <= ts.hour <= 21 or 10 <= ts.hour <= 13
    current = payload.current_amps if payload.current_amps is not None else round((payload.power_kw * 1000.0) / payload.voltage, 2)

    reading = EnergyReading(
        organization_id=ctx.organization_id,
        appliance_id=payload.appliance_id,
        building_id=payload.building_id,
        department_id=payload.department_id,
        recorded_at=ts,
        power_kw=payload.power_kw,
        energy_kwh=payload.energy_kwh,
        voltage=payload.voltage,
        current_amps=current,
        power_factor=payload.power_factor,
        is_peak_hour=is_peak,
        is_simulated=payload.is_simulated,
        source_type=payload.source_type,
        sensor_id=payload.sensor_id,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)

    evaluate_and_trigger_alerts(db, ctx.organization_id)
    return reading


@router.post("/simulate-pulse")
def simulate_live_iot_pulse(
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    """Generate a realistic simulated IoT telemetry pulse across active appliances."""
    appliances = (
        db.query(Appliance)
        .filter(Appliance.organization_id == ctx.organization_id, Appliance.is_active.is_(True))
        .all()
    )
    if not appliances:
        raise HTTPException(status_code=400, detail="Add at least one active appliance before simulating readings")

    now = datetime.now(timezone.utc)
    is_peak = 17 <= now.hour <= 21 or 10 <= now.hour <= 13
    created = []
    for app in appliances:
        base_kw = (app.rated_power_watts / 1000.0) * (app.daily_operating_hours / 24.0)
        power_kw = round(max(0.02, base_kw * random.uniform(0.85, 1.3)), 3)
        reading = EnergyReading(
            organization_id=ctx.organization_id,
            appliance_id=app.id,
            building_id=app.building_id,
            department_id=app.department_id,
            recorded_at=now,
            power_kw=power_kw,
            energy_kwh=round(power_kw * 1.0, 3),
            voltage=round(230.0 + random.uniform(-2.5, 2.5), 1),
            current_amps=round((power_kw * 1000.0) / 230.0, 2),
            power_factor=0.95,
            is_peak_hour=is_peak,
            is_simulated=True,
            source_type="simulated_iot",
            sensor_id=f"SIM-{ctx.organization_id}-{app.id}",
        )
        db.add(reading)
        created.append(reading)

    db.commit()
    evaluate_and_trigger_alerts(db, ctx.organization_id)
    return {"inserted": len(created), "is_simulated": True, "recorded_at": now.isoformat()}
