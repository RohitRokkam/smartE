from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    org_type: str = Field(default="office", pattern="^(household|small_business|office|commercial|enterprise|industrial)$")
    industry: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None, max_length=300)
    monthly_budget_kwh: float = Field(default=5000.0, gt=0)
    monthly_budget_cost: float = Field(default=50000.0, gt=0)
    currency: str = Field(default="INR", max_length=10)


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    org_type: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None
    monthly_budget_kwh: Optional[float] = Field(default=None, gt=0)
    monthly_budget_cost: Optional[float] = Field(default=None, gt=0)
    currency: Optional[str] = None


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    org_type: str
    industry: Optional[str] = None
    address: Optional[str] = None
    monthly_budget_kwh: float
    monthly_budget_cost: float
    currency: str
    is_active: bool
    created_at: datetime


class BuildingCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    code: Optional[str] = Field(default=None, max_length=30)
    address: Optional[str] = None
    area_sqft: Optional[float] = Field(default=None, gt=0)
    energy_budget_kwh: float = Field(default=5000.0, gt=0)


class BuildingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    name: str
    code: Optional[str] = None
    address: Optional[str] = None
    area_sqft: Optional[float] = None
    energy_budget_kwh: float
    created_at: datetime


class FloorCreate(BaseModel):
    building_id: int
    name: str = Field(..., min_length=1, max_length=100)
    floor_number: int = 1


class FloorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    building_id: int
    name: str
    floor_number: int


class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    building_id: Optional[int] = None
    description: Optional[str] = None
    monthly_budget_kwh: float = Field(default=2000.0, gt=0)


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    building_id: Optional[int] = None
    name: str
    description: Optional[str] = None
    monthly_budget_kwh: float


class RoomCreate(BaseModel):
    floor_id: int
    department_id: Optional[int] = None
    name: str = Field(..., min_length=1, max_length=120)
    room_type: str = "office"


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    floor_id: int
    department_id: Optional[int] = None
    name: str
    room_type: str


class EmployeeInviteRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(default="EmployeePass123!", min_length=8)
    member_role: str = Field(default="company_employee", pattern="^(company_admin|company_employee)$")
    department_id: Optional[int] = None
    job_title: Optional[str] = None


class EmployeeUpdateRequest(BaseModel):
    member_role: Optional[str] = Field(default=None, pattern="^(company_admin|company_employee)$")
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    is_active: Optional[bool] = None


class EmployeeOut(BaseModel):
    member_id: int
    user_id: int
    email: str
    full_name: str
    member_role: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    job_title: Optional[str] = None
    is_active: bool
    created_at: datetime
