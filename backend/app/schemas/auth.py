from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    account_type: str = Field(default="household", pattern="^(household|small_business|office|commercial|enterprise|industrial)$")
    organization_name: Optional[str] = Field(default=None, max_length=180)
    role_name: Optional[str] = Field(default=None)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=40)
    theme_preference: Optional[str] = Field(default=None, pattern="^(light|dark)$")
    currency: Optional[str] = Field(default=None, max_length=10)
    timezone_str: Optional[str] = Field(default=None, max_length=64)
    notification_preferences: Optional[str] = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role_name: str
    organization_id: Optional[int] = None
    organization_name: Optional[str] = None
    organization_type: Optional[str] = None
    phone: Optional[str] = None
    theme_preference: str = "light"
    currency: str = "INR"
    timezone_str: str = "UTC"
    notification_preferences: str = "{}"
    is_active: bool = True
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse
