from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import sanitize_text
from app.database.session import get_db
from app.models import Bill, ElectricityTariff
from app.schemas.operations import BillCalculateRequest, BillOut, TariffCreateUpdate, TariffOut
from app.services.billing_service import calculate_and_optionally_save_bill, get_active_tariff
from app.services.deps import AuthContext, get_auth_context, require_roles

router = APIRouter(prefix="/billing", tags=["Electricity Billing & Tariffs"])


@router.get("/tariff", response_model=TariffOut)
def get_tariff(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return get_active_tariff(db, ctx.organization_id)


@router.put("/tariff", response_model=TariffOut)
def update_tariff(
    payload: TariffCreateUpdate,
    ctx: AuthContext = Depends(require_roles("household_user", "company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    tariff = get_active_tariff(db, ctx.organization_id)
    tariff.name = sanitize_text(payload.name) or tariff.name
    tariff.rate_per_kwh = payload.rate_per_kwh
    tariff.peak_rate_per_kwh = payload.peak_rate_per_kwh
    tariff.fixed_monthly_charge = payload.fixed_monthly_charge
    tariff.tax_percent = payload.tax_percent
    tariff.additional_charges = payload.additional_charges
    tariff.currency = payload.currency
    db.commit()
    db.refresh(tariff)
    return tariff


@router.post("/calculate")
def calculate_bill(
    payload: BillCalculateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    return calculate_and_optionally_save_bill(
        db=db,
        organization_id=ctx.organization_id,
        total_kwh=payload.total_kwh,
        peak_kwh=payload.peak_kwh,
        rate_per_kwh=payload.rate_per_kwh,
        peak_rate_per_kwh=payload.peak_rate_per_kwh,
        fixed_monthly_charge=payload.fixed_monthly_charge,
        additional_charges=payload.additional_charges,
        tax_percent=payload.tax_percent,
        billing_month=payload.billing_month,
        save_bill=payload.save_bill,
    )


@router.get("/bills", response_model=List[BillOut])
def list_bills(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return (
        db.query(Bill)
        .filter(Bill.organization_id == ctx.organization_id)
        .order_by(Bill.billing_month.desc(), Bill.id.desc())
        .all()
    )


@router.patch("/bills/{bill_id}/status", response_model=BillOut)
def update_bill_status(
    bill_id: int,
    status: str,
    ctx: AuthContext = Depends(require_roles("household_user", "company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    if status not in ("estimated", "generated", "paid"):
        raise HTTPException(status_code=400, detail="Invalid bill status")
    bill = db.query(Bill).filter(Bill.id == bill_id, Bill.organization_id == ctx.organization_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    bill.status = status
    db.commit()
    db.refresh(bill)
    return bill
