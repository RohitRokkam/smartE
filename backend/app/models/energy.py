from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Appliance(Base):
    __tablename__ = "appliances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    building_id: Mapped[int | None] = mapped_column(ForeignKey("buildings.id", ondelete="SET NULL"), nullable=True, index=True)
    floor_id: Mapped[int | None] = mapped_column(ForeignKey("floors.id", ondelete="SET NULL"), nullable=True, index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="SET NULL"), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    rated_power_watts: Mapped[float] = mapped_column(Float, nullable=False)
    daily_operating_hours: Mapped[float] = mapped_column(Float, nullable=False, default=4.0)
    efficiency_rating: Mapped[str] = mapped_column(String(20), default="B")  # A+, A, B, C, D
    standby_watts: Mapped[float] = mapped_column(Float, default=2.0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_smart_device: Mapped[bool] = mapped_column(Boolean, default=False)
    device_identifier: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    readings: Mapped[list["EnergyReading"]] = relationship(
        "EnergyReading", back_populates="appliance", cascade="all, delete-orphan"
    )


class EnergyReading(Base):
    """Granular time-series IoT or simulated smart meter readings."""

    __tablename__ = "energy_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    appliance_id: Mapped[int | None] = mapped_column(ForeignKey("appliances.id", ondelete="CASCADE"), nullable=True, index=True)
    building_id: Mapped[int | None] = mapped_column(ForeignKey("buildings.id", ondelete="SET NULL"), nullable=True, index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)

    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    voltage: Mapped[float] = mapped_column(Float, default=230.0)
    current_amps: Mapped[float] = mapped_column(Float, default=0.0)
    power_factor: Mapped[float] = mapped_column(Float, default=0.95)
    is_peak_hour: Mapped[bool] = mapped_column(Boolean, default=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(40), default="simulated_iot")  # simulated_iot, smart_meter, mqtt_sensor
    sensor_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    appliance: Mapped["Appliance | None"] = relationship("Appliance", back_populates="readings")

    __table_args__ = (
        Index("ix_energy_readings_org_time", "organization_id", "recorded_at"),
        Index("ix_energy_readings_org_sim", "organization_id", "is_simulated"),
    )


class ConsumptionRecord(Base):
    """Aggregated daily/monthly consumption summaries for fast analytics and billing."""

    __tablename__ = "consumption_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    building_id: Mapped[int | None] = mapped_column(ForeignKey("buildings.id", ondelete="SET NULL"), nullable=True, index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    period_type: Mapped[str] = mapped_column(String(20), nullable=False, default="daily")  # hourly, daily, monthly
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    total_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    peak_kw: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    off_peak_kwh: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    carbon_kg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_consumption_records_org_period", "organization_id", "period_type", "period_start"),)
