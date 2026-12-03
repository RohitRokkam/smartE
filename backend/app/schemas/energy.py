from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


APPLIANCE_CATEGORIES = [
    "Air conditioners",
    "Fans",
    "Refrigerators",
    "Lights",
    "Computers",
    "Washing machines",
    "Water heaters",
    "Motors",
    "Other appliances",
]


class ApplianceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    category: str = Field(..., min_length=2, max_length=60)
    rated_power_watts: float = Field(..., gt=0, le=500000)
    daily_operating_hours: float = Field(default=4.0, ge=0, le=24)
    efficiency_rating: str = Field(default="B", pattern="^(A\\+|A|B|C|D)$")
    standby_watts: float = Field(default=2.0, ge=0, le=5000)
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    department_id: Optional[int] = None
    room_id: Optional[int] = None
    is_active: bool = True
    is_smart_device: bool = False
    device_identifier: Optional[str] = None


class ApplianceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    category: Optional[str] = None
    rated_power_watts: Optional[float] = Field(default=None, gt=0, le=500000)
    daily_operating_hours: Optional[float] = Field(default=None, ge=0, le=24)
    efficiency_rating: Optional[str] = Field(default=None, pattern="^(A\\+|A|B|C|D)$")
    standby_watts: Optional[float] = Field(default=None, ge=0, le=5000)
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    department_id: Optional[int] = None
    room_id: Optional[int] = None
    is_active: Optional[bool] = None
    is_smart_device: Optional[bool] = None


class ApplianceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    department_id: Optional[int] = None
    room_id: Optional[int] = None
    name: str
    category: str
    rated_power_watts: float
    daily_operating_hours: float
    efficiency_rating: str
    standby_watts: float
    is_active: bool
    is_smart_device: bool
    device_identifier: Optional[str] = None
    estimated_daily_kwh: float = 0.0
    estimated_monthly_kwh: float = 0.0
    estimated_monthly_cost: float = 0.0
    created_at: datetime


class EnergyReadingCreate(BaseModel):
    appliance_id: Optional[int] = None
    building_id: Optional[int] = None
    department_id: Optional[int] = None
    power_kw: float = Field(..., ge=0)
    energy_kwh: float = Field(..., ge=0)
    voltage: float = Field(default=230.0, gt=0)
    current_amps: Optional[float] = None
    power_factor: float = Field(default=0.95, ge=0.1, le=1.0)
    is_simulated: bool = False
    source_type: str = Field(default="smart_meter", pattern="^(simulated_iot|smart_meter|mqtt_sensor)$")
    sensor_id: Optional[str] = None
    recorded_at: Optional[datetime] = None


class EnergyReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    appliance_id: Optional[int] = None
    building_id: Optional[int] = None
    department_id: Optional[int] = None
    recorded_at: datetime
    power_kw: float
    energy_kwh: float
    voltage: float
    current_amps: float
    power_factor: float
    is_peak_hour: bool
    is_simulated: bool
    source_type: str
    sensor_id: Optional[str] = None
