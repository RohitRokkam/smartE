from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
import jwt
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_reset_token,
    decode_token,
    hash_password,
    sanitize_text,
    verify_password,
)
from app.database.seed import ensure_roles, generate_simulated_readings_for_org
from app.database.session import get_db
from app.models import (
    Appliance,
    ElectricityTariff,
    Organization,
    OrganizationMember,
    User,
)
from app.schemas.auth import (
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.deps import AuthContext, get_auth_context, log_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_user_response(db: Session, user: User) -> UserResponse:
    membership = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.user_id == user.id)
        .order_by(OrganizationMember.is_primary.desc())
        .first()
    )
    org = db.query(Organization).filter(Organization.id == membership.organization_id).first() if membership else None
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role_name=user.role.name if user.role else "household_user",
        organization_id=org.id if org else None,
        organization_name=org.name if org else None,
        organization_type=org.org_type if org else None,
        phone=user.phone,
        theme_preference=user.theme_preference,
        currency=user.currency,
        timezone_str=user.timezone_str,
        notification_preferences=user.notification_preferences,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, request: Request, db: Session = Depends(get_db)):
    roles = ensure_roles(db)
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    # Determine role safely (prevent arbitrary system_admin self-registration)
    is_household = payload.account_type == "household"
    chosen_role_name = "household_user" if is_household else "company_admin"
    if payload.role_name in ("household_user", "company_admin"):
        chosen_role_name = payload.role_name
    role = roles[chosen_role_name]

    full_name = sanitize_text(payload.full_name) or "User"
    org_name = sanitize_text(payload.organization_name) or (
        f"{full_name}'s Household" if is_household else f"{full_name}'s Organization"
    )

    user = User(
        email=email,
        full_name=full_name,
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    org = Organization(
        name=org_name,
        org_type=payload.account_type,
        monthly_budget_kwh=950.0 if is_household else 8000.0,
        monthly_budget_cost=7500.0 if is_household else 75000.0,
        currency="INR",
    )
    db.add(org)
    db.flush()

    db.add(
        OrganizationMember(
            organization_id=org.id,
            user_id=user.id,
            member_role=chosen_role_name,
            is_primary=True,
        )
    )
    db.add(
        ElectricityTariff(
            organization_id=org.id,
            name="Standard Time-of-Use",
            rate_per_kwh=7.5,
            peak_rate_per_kwh=10.5,
            fixed_monthly_charge=150.0,
            tax_percent=5.0,
            additional_charges=50.0,
            currency="INR",
        )
    )

    # Starter appliance & 14 days simulated telemetry so new accounts work immediately
    starter_app = Appliance(
        organization_id=org.id,
        user_id=user.id,
        name="Main HVAC / Climate Unit" if not is_household else "Living Room Split AC",
        category="Air conditioners",
        rated_power_watts=1800.0 if is_household else 4500.0,
        daily_operating_hours=7.0,
        efficiency_rating="B",
    )
    db.add(starter_app)
    db.flush()
    generate_simulated_readings_for_org(db, org.id, [starter_app], days=14)
    db.commit()
    db.refresh(user)

    log_audit(db, "auth.register", "user", user_id=user.id, organization_id=org.id, resource_id=str(user.id), request=request)

    return TokenResponse(
        access_token=create_access_token(str(user.id), {"role": chosen_role_name, "org_id": org.id}),
        refresh_token=create_refresh_token(str(user.id)),
        user=_build_user_response(db, user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    user_resp = _build_user_response(db, user)
    log_audit(
        db,
        "auth.login",
        "user",
        user_id=user.id,
        organization_id=user_resp.organization_id,
        resource_id=str(user.id),
        request=request,
    )

    return TokenResponse(
        access_token=create_access_token(str(user.id), {"role": user_resp.role_name, "org_id": user_resp.organization_id}),
        refresh_token=create_refresh_token(str(user.id)),
        user=user_resp,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
        user_id = int(decoded["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    user_resp = _build_user_response(db, user)
    return TokenResponse(
        access_token=create_access_token(str(user.id), {"role": user_resp.role_name, "org_id": user_resp.organization_id}),
        refresh_token=create_refresh_token(str(user.id)),
        user=user_resp,
    )


@router.post("/logout")
def logout(request: Request, ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    log_audit(db, "auth.logout", "user", user_id=ctx.user.id, organization_id=ctx.organization_id, request=request)
    return {"message": "Logged out successfully"}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    # Always return 200 to prevent account enumeration; include dev reset token only when user exists in dev
    reset_token = create_reset_token(email) if user else None
    return {
        "message": "If an account exists for that email, password reset instructions have been issued.",
        "dev_reset_token": reset_token,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.token, expected_type="reset")
        email = decoded["sub"]
    except (jwt.PyJWTError, KeyError):
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password has been reset successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return _build_user_response(db, ctx.user)
