from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.models import Bill, ElectricityTariff


def get_active_tariff(db: Session, organization_id: int) -> ElectricityTariff:
    tariff = (
        db.query(ElectricityTariff)
        .filter(ElectricityTariff.organization_id == organization_id, ElectricityTariff.is_active.is_(True))
        .order_by(ElectricityTariff.id.desc())
        .first()
    )
    if not tariff:
        tariff = ElectricityTariff(
            organization_id=organization_id,
            name="Default Tariff",
            rate_per_kwh=7.5,
            peak_rate_per_kwh=10.5,
            fixed_monthly_charge=150.0,
            tax_percent=5.0,
            additional_charges=50.0,
            currency="INR",
        )
        db.add(tariff)
        db.commit()
        db.refresh(tariff)
    return tariff


def compute_bill_breakdown(
    total_kwh: float,
    peak_kwh: float,
    rate_per_kwh: float,
    peak_rate_per_kwh: float,
    fixed_monthly_charge: float,
    additional_charges: float,
    tax_percent: float,
) -> dict:
    """Deterministic electricity bill calculator."""
    clamped_peak = min(max(0.0, peak_kwh), max(0.0, total_kwh))
    off_peak_kwh = max(0.0, total_kwh - clamped_peak)

    energy_charge = round((off_peak_kwh * rate_per_kwh) + (clamped_peak * peak_rate_per_kwh), 2)
    subtotal = energy_charge + fixed_monthly_charge + additional_charges
    tax_amount = round(subtotal * (tax_percent / 100.0), 2)
    total_amount = round(subtotal + tax_amount, 2)

    return {
        "total_kwh": round(total_kwh, 2),
        "peak_kwh": round(clamped_peak, 2),
        "off_peak_kwh": round(off_peak_kwh, 2),
        "energy_charge": energy_charge,
        "fixed_charge": round(fixed_monthly_charge, 2),
        "additional_charges": round(additional_charges, 2),
        "tax_amount": tax_amount,
        "total_amount": total_amount,
    }


def calculate_and_optionally_save_bill(
    db: Session,
    organization_id: int,
    total_kwh: float,
    peak_kwh: float = 0.0,
    rate_per_kwh: Optional[float] = None,
    peak_rate_per_kwh: Optional[float] = None,
    fixed_monthly_charge: Optional[float] = None,
    additional_charges: Optional[float] = None,
    tax_percent: Optional[float] = None,
    billing_month: Optional[str] = None,
    save_bill: bool = False,
) -> dict:
    tariff = get_active_tariff(db, organization_id)

    r_base = rate_per_kwh if rate_per_kwh is not None else tariff.rate_per_kwh
    r_peak = peak_rate_per_kwh if peak_rate_per_kwh is not None else tariff.peak_rate_per_kwh
    f_charge = fixed_monthly_charge if fixed_monthly_charge is not None else tariff.fixed_monthly_charge
    add_charge = additional_charges if additional_charges is not None else tariff.additional_charges
    tax_pct = tax_percent if tax_percent is not None else tariff.tax_percent

    breakdown = compute_bill_breakdown(
        total_kwh=total_kwh,
        peak_kwh=peak_kwh,
        rate_per_kwh=r_base,
        peak_rate_per_kwh=r_peak,
        fixed_monthly_charge=f_charge,
        additional_charges=add_charge,
        tax_percent=tax_pct,
    )

    prev_bill = (
        db.query(Bill)
        .filter(Bill.organization_id == organization_id)
        .order_by(Bill.billing_month.desc(), Bill.id.desc())
        .first()
    )
    prev_amount = prev_bill.total_amount if prev_bill else None
    delta_amount = round(breakdown["total_amount"] - prev_amount, 2) if prev_amount is not None else None
    delta_percent = (
        round((delta_amount / prev_amount) * 100.0, 2)
        if prev_amount and prev_amount > 0 and delta_amount is not None
        else None
    )

    saved_bill_id = None
    month_label = billing_month or datetime.now(timezone.utc).strftime("%Y-%m")
    if save_bill:
        bill = Bill(
            organization_id=organization_id,
            tariff_id=tariff.id,
            billing_month=month_label,
            total_kwh=breakdown["total_kwh"],
            peak_kwh=breakdown["peak_kwh"],
            off_peak_kwh=breakdown["off_peak_kwh"],
            energy_charge=breakdown["energy_charge"],
            fixed_charge=breakdown["fixed_charge"],
            additional_charges=breakdown["additional_charges"],
            tax_amount=breakdown["tax_amount"],
            total_amount=breakdown["total_amount"],
            previous_bill_amount=prev_amount,
            status="estimated",
            is_predicted=False,
        )
        db.add(bill)
        db.commit()
        db.refresh(bill)
        saved_bill_id = bill.id

    return {
        **breakdown,
        "billing_month": month_label,
        "currency": tariff.currency,
        "tariff_name": tariff.name,
        "previous_bill_amount": prev_amount,
        "delta_amount": delta_amount,
        "delta_percent": delta_percent,
        "saved_bill_id": saved_bill_id,
    }
