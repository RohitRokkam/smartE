from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TariffCreateUpdate(BaseModel):
    name: str = Field(default="Standard Tariff", max_length=120)
    rate_per_kwh: float = Field(..., gt=0)
    peak_rate_per_kwh: float = Field(..., gt=0)
    fixed_monthly_charge: float = Field(default=150.0, ge=0)
    tax_percent: float = Field(default=5.0, ge=0, le=100)
    additional_charges: float = Field(default=0.0, ge=0)
    currency: str = Field(default="INR", max_length=10)


class TariffOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    name: str
    rate_per_kwh: float
    peak_rate_per_kwh: float
    fixed_monthly_charge: float
    tax_percent: float
    additional_charges: float
    currency: str
    is_active: bool


class BillCalculateRequest(BaseModel):
    total_kwh: float = Field(..., ge=0)
    peak_kwh: float = Field(default=0.0, ge=0)
    rate_per_kwh: Optional[float] = Field(default=None, gt=0)
    peak_rate_per_kwh: Optional[float] = Field(default=None, gt=0)
    fixed_monthly_charge: Optional[float] = Field(default=None, ge=0)
    additional_charges: Optional[float] = Field(default=None, ge=0)
    tax_percent: Optional[float] = Field(default=None, ge=0, le=100)
    billing_month: Optional[str] = None
    save_bill: bool = False


class BillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    billing_month: str
    total_kwh: float
    peak_kwh: float
    off_peak_kwh: float
    energy_charge: float
    fixed_charge: float
    additional_charges: float
    tax_amount: float
    total_amount: float
    previous_bill_amount: Optional[float] = None
    status: str
    is_predicted: bool
    created_at: datetime


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    appliance_id: Optional[int] = None
    alert_type: str
    severity: str
    title: str
    message: str
    metric_value: Optional[float] = None
    threshold_value: Optional[float] = None
    is_resolved: bool
    resolved_at: Optional[datetime] = None
    created_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    user_id: int
    alert_id: Optional[int] = None
    title: str
    body: str
    channel: str
    is_read: bool
    created_at: datetime


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    appliance_id: Optional[int] = None
    category: str
    priority: str
    title: str
    description: str
    estimated_monthly_kwh_savings: Optional[float] = None
    estimated_monthly_cost_savings: Optional[float] = None
    status: str
    created_at: datetime


class ReportGenerateRequest(BaseModel):
    report_type: str = Field(
        default="monthly",
        pattern="^(daily|weekly|monthly|yearly|appliance|department|company|savings)$",
    )
    period_label: Optional[str] = None


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    report_type: str
    title: str
    period_label: str
    summary_json: str
    file_format: str
    created_at: datetime


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[int] = None


class AgentChatResponse(BaseModel):
    conversation_id: int
    reply: str
    agents_invoked: List[str]
    provider_mode: str
    structured_data: dict = {}


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    user_id: int
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: str
    content: str
    agents_invoked: Optional[str] = None
    created_at: datetime
