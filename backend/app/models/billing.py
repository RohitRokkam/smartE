from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ElectricityTariff(Base):
    __tablename__ = "electricity_tariffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, default="Standard Tariff")
    rate_per_kwh: Mapped[float] = mapped_column(Float, nullable=False, default=7.5)
    peak_rate_per_kwh: Mapped[float] = mapped_column(Float, nullable=False, default=10.5)
    fixed_monthly_charge: Mapped[float] = mapped_column(Float, nullable=False, default=150.0)
    tax_percent: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    additional_charges: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    tier_config_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Bill(Base):
    __tablename__ = "bills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    tariff_id: Mapped[int | None] = mapped_column(ForeignKey("electricity_tariffs.id", ondelete="SET NULL"), nullable=True)
    billing_month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)  # YYYY-MM
    total_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    peak_kwh: Mapped[float] = mapped_column(Float, default=0.0)
    off_peak_kwh: Mapped[float] = mapped_column(Float, default=0.0)
    energy_charge: Mapped[float] = mapped_column(Float, nullable=False)
    fixed_charge: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    additional_charges: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    tax_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    previous_bill_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="estimated")  # estimated, generated, paid
    is_predicted: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_bills_org_month", "organization_id", "billing_month"),)
