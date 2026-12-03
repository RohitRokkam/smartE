from dataclasses import dataclass
import json
from typing import Iterable, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database.session import get_db
from app.models import AuditLog, Organization, OrganizationMember, User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    role_name: str
    organization_id: int
    organization: Organization
    member_role: str
    department_id: Optional[int] = None


def log_audit(
    db: Session,
    action: str,
    resource_type: str,
    user_id: Optional[int] = None,
    organization_id: Optional[int] = None,
    resource_id: Optional[str] = None,
    request: Optional[Request] = None,
    details: Optional[dict] = None,
) -> None:
    ip_addr = None
    if request:
        forwarded = request.headers.get("X-Forwarded-For")
        ip_addr = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else None)
    db.add(
        AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            ip_address=ip_addr,
            details_json=json.dumps(details) if details else None,
        )
    )
    db.commit()


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
        )
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive",
        )
    return user


def get_auth_context(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthContext:
    """Resolve the active organization and enforce strict multi-tenant membership isolation."""
    requested_org_id = request.headers.get("X-Organization-Id")
    role_name = user.role.name if user.role else "household_user"

    memberships = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.user_id == user.id)
        .all()
    )

    if requested_org_id:
        try:
            org_id = int(requested_org_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid X-Organization-Id header")
        membership = next((m for m in memberships if m.organization_id == org_id), None)
        if not membership and role_name != "system_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to requested organization",
            )
        org = db.query(Organization).filter(Organization.id == org_id, Organization.is_active.is_(True)).first()
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")
        return AuthContext(
            user=user,
            role_name=role_name,
            organization_id=org.id,
            organization=org,
            member_role=membership.member_role if membership else role_name,
            department_id=membership.department_id if membership else None,
        )

    primary = next((m for m in memberships if m.is_primary), memberships[0] if memberships else None)
    if primary:
        org = db.query(Organization).filter(Organization.id == primary.organization_id).first()
        if org:
            return AuthContext(
                user=user,
                role_name=role_name,
                organization_id=org.id,
                organization=org,
                member_role=primary.member_role,
                department_id=primary.department_id,
            )

    if role_name == "system_admin":
        org = db.query(Organization).first()
        if org:
            return AuthContext(
                user=user,
                role_name=role_name,
                organization_id=org.id,
                organization=org,
                member_role="system_admin",
            )

    raise HTTPException(status_code=403, detail="No active organization membership found")


def require_roles(*allowed_roles: Iterable[str]):
    flat_roles = set()
    for r in allowed_roles:
        if isinstance(r, (list, tuple, set)):
            flat_roles.update(r)
        else:
            flat_roles.add(r)

    def _dependency(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if ctx.role_name not in flat_roles and ctx.member_role not in flat_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action",
            )
        return ctx

    return _dependency
