from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import sanitize_text
from app.database.session import get_db
from app.models import Appliance
from app.schemas.energy import APPLIANCE_CATEGORIES, ApplianceCreate, ApplianceOut, ApplianceUpdate
from app.services.billing_service import get_active_tariff
from app.services.deps import AuthContext, get_auth_context, log_audit

router = APIRouter(prefix="/appliances", tags=["Appliances"])


def _serialize_appliance(a: Appliance, rate_per_kwh: float) -> ApplianceOut:
    active_kwh = (a.rated_power_watts / 1000.0) * a.daily_operating_hours if a.is_active else 0.0
    standby_kwh = (a.standby_watts / 1000.0) * max(0.0, 24.0 - a.daily_operating_hours) if a.is_active else 0.0
    daily_kwh = round(active_kwh + standby_kwh, 3)
    monthly_kwh = round(daily_kwh * 30.0, 2)
    monthly_cost = round(monthly_kwh * rate_per_kwh, 2)
    return ApplianceOut(
        id=a.id,
        organization_id=a.organization_id,
        building_id=a.building_id,
        floor_id=a.floor_id,
        department_id=a.department_id,
        room_id=a.room_id,
        name=a.name,
        category=a.category,
        rated_power_watts=a.rated_power_watts,
        daily_operating_hours=a.daily_operating_hours,
        efficiency_rating=a.efficiency_rating,
        standby_watts=a.standby_watts,
        is_active=a.is_active,
        is_smart_device=a.is_smart_device,
        device_identifier=a.device_identifier,
        estimated_daily_kwh=daily_kwh,
        estimated_monthly_kwh=monthly_kwh,
        estimated_monthly_cost=monthly_cost,
        created_at=a.created_at,
    )


@router.get("/categories")
def list_categories():
    return {"categories": APPLIANCE_CATEGORIES}


@router.get("", response_model=List[ApplianceOut])
def list_appliances(
    category: Optional[str] = Query(default=None),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    tariff = get_active_tariff(db, ctx.organization_id)
    q = db.query(Appliance).filter(Appliance.organization_id == ctx.organization_id)
    if ctx.member_role == "company_employee" and ctx.department_id is not None:
        q = q.filter(Appliance.department_id == ctx.department_id)
    if category:
        q = q.filter(Appliance.category == category)
    items = q.order_by(Appliance.id.desc()).all()
    return [_serialize_appliance(a, tariff.rate_per_kwh) for a in items]


@router.post("", response_model=ApplianceOut, status_code=201)
def create_appliance(
    payload: ApplianceCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    tariff = get_active_tariff(db, ctx.organization_id)
    a = Appliance(
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
        building_id=payload.building_id,
        floor_id=payload.floor_id,
        department_id=payload.department_id or ctx.department_id,
        room_id=payload.room_id,
        name=sanitize_text(payload.name) or "Appliance",
        category=payload.category if payload.category in APPLIANCE_CATEGORIES else "Other appliances",
        rated_power_watts=payload.rated_power_watts,
        daily_operating_hours=payload.daily_operating_hours,
        efficiency_rating=payload.efficiency_rating,
        standby_watts=payload.standby_watts,
        is_active=payload.is_active,
        is_smart_device=payload.is_smart_device,
        device_identifier=sanitize_text(payload.device_identifier),
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    log_audit(db, "appliance.created", "appliance", user_id=ctx.user.id, organization_id=ctx.organization_id, resource_id=str(a.id))
    return _serialize_appliance(a, tariff.rate_per_kwh)


@router.put("/{appliance_id}", response_model=ApplianceOut)
def update_appliance(
    appliance_id: int,
    payload: ApplianceUpdate,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    a = db.query(Appliance).filter(Appliance.id == appliance_id, Appliance.organization_id == ctx.organization_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appliance not found")

    if payload.name is not None:
        a.name = sanitize_text(payload.name) or a.name
    if payload.category is not None:
        a.category = payload.category if payload.category in APPLIANCE_CATEGORIES else "Other appliances"
    if payload.rated_power_watts is not None:
        a.rated_power_watts = payload.rated_power_watts
    if payload.daily_operating_hours is not None:
        a.daily_operating_hours = payload.daily_operating_hours
    if payload.efficiency_rating is not None:
        a.efficiency_rating = payload.efficiency_rating
    if payload.standby_watts is not None:
        a.standby_watts = payload.standby_watts
    if payload.building_id is not None:
        a.building_id = payload.building_id
    if payload.floor_id is not None:
        a.floor_id = payload.floor_id
    if payload.department_id is not None:
        a.department_id = payload.department_id
    if payload.room_id is not None:
        a.room_id = payload.room_id
    if payload.is_active is not None:
        a.is_active = payload.is_active
    if payload.is_smart_device is not None:
        a.is_smart_device = payload.is_smart_device

    db.commit()
    db.refresh(a)
    tariff = get_active_tariff(db, ctx.organization_id)
    return _serialize_appliance(a, tariff.rate_per_kwh)


@router.delete("/{appliance_id}", status_code=204)
def delete_appliance(
    appliance_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    a = db.query(Appliance).filter(Appliance.id == appliance_id, Appliance.organization_id == ctx.organization_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appliance not found")
    db.delete(a)
    db.commit()
    log_audit(db, "appliance.deleted", "appliance", user_id=ctx.user.id, organization_id=ctx.organization_id, resource_id=str(appliance_id))
