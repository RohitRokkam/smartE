from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import hash_password, sanitize_text
from app.database.seed import ensure_roles
from app.database.session import get_db
from app.models import (
    Building,
    Department,
    ElectricityTariff,
    Floor,
    Organization,
    OrganizationMember,
    Room,
    User,
)
from app.schemas.organization import (
    BuildingCreate,
    BuildingOut,
    DepartmentCreate,
    DepartmentOut,
    EmployeeInviteRequest,
    EmployeeOut,
    EmployeeUpdateRequest,
    FloorCreate,
    FloorOut,
    OrganizationCreate,
    OrganizationOut,
    OrganizationUpdate,
    RoomCreate,
    RoomOut,
)
from app.services.analytics_service import get_organization_analytics
from app.services.deps import AuthContext, get_auth_context, log_audit, require_roles

router = APIRouter(prefix="/organizations", tags=["Organizations & Company Management"])


@router.get("/mine", response_model=List[OrganizationOut])
def list_my_organizations(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    if ctx.role_name == "system_admin":
        return db.query(Organization).order_by(Organization.id.asc()).all()
    org_ids = [
        m.organization_id
        for m in db.query(OrganizationMember).filter(OrganizationMember.user_id == ctx.user.id).all()
    ]
    return db.query(Organization).filter(Organization.id.in_(org_ids)).all()


@router.get("/current", response_model=OrganizationOut)
def get_current_organization(ctx: AuthContext = Depends(get_auth_context)):
    return ctx.organization


@router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    org = Organization(
        name=sanitize_text(payload.name) or "New Organization",
        org_type=payload.org_type,
        industry=sanitize_text(payload.industry),
        address=sanitize_text(payload.address),
        monthly_budget_kwh=payload.monthly_budget_kwh,
        monthly_budget_cost=payload.monthly_budget_cost,
        currency=payload.currency,
    )
    db.add(org)
    db.flush()
    db.add(
        OrganizationMember(
            organization_id=org.id,
            user_id=ctx.user.id,
            member_role="company_admin" if payload.org_type != "household" else "household_user",
            is_primary=False,
        )
    )
    db.add(
        ElectricityTariff(
            organization_id=org.id,
            name="Standard Tariff",
            rate_per_kwh=7.5,
            peak_rate_per_kwh=10.5,
            fixed_monthly_charge=150.0,
            tax_percent=5.0,
            additional_charges=50.0,
            currency=payload.currency,
        )
    )
    db.commit()
    db.refresh(org)
    log_audit(db, "organization.created", "organization", user_id=ctx.user.id, organization_id=org.id, resource_id=str(org.id))
    return org


@router.put("/current", response_model=OrganizationOut)
def update_current_organization(
    payload: OrganizationUpdate,
    ctx: AuthContext = Depends(require_roles("household_user", "company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    org = ctx.organization
    if payload.name is not None:
        org.name = sanitize_text(payload.name) or org.name
    if payload.org_type is not None:
        org.org_type = payload.org_type
    if payload.industry is not None:
        org.industry = sanitize_text(payload.industry)
    if payload.address is not None:
        org.address = sanitize_text(payload.address)
    if payload.monthly_budget_kwh is not None:
        org.monthly_budget_kwh = payload.monthly_budget_kwh
    if payload.monthly_budget_cost is not None:
        org.monthly_budget_cost = payload.monthly_budget_cost
    if payload.currency is not None:
        org.currency = payload.currency
    db.commit()
    db.refresh(org)
    return org


@router.get("/analytics")
def organization_analytics(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return get_organization_analytics(db, ctx.organization_id)


# --- Buildings ---
@router.get("/buildings", response_model=List[BuildingOut])
def list_buildings(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return db.query(Building).filter(Building.organization_id == ctx.organization_id).order_by(Building.id.asc()).all()


@router.post("/buildings", response_model=BuildingOut, status_code=201)
def create_building(
    payload: BuildingCreate,
    ctx: AuthContext = Depends(require_roles("household_user", "company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    b = Building(
        organization_id=ctx.organization_id,
        name=sanitize_text(payload.name) or "Building",
        code=sanitize_text(payload.code),
        address=sanitize_text(payload.address),
        area_sqft=payload.area_sqft,
        energy_budget_kwh=payload.energy_budget_kwh,
    )
    db.add(b)
    db.commit()
    db.refresh(b)
    return b


@router.delete("/buildings/{building_id}", status_code=204)
def delete_building(
    building_id: int,
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    b = db.query(Building).filter(Building.id == building_id, Building.organization_id == ctx.organization_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Building not found")
    db.delete(b)
    db.commit()


# --- Floors ---
@router.get("/floors", response_model=List[FloorOut])
def list_floors(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return db.query(Floor).filter(Floor.organization_id == ctx.organization_id).order_by(Floor.floor_number.asc()).all()


@router.post("/floors", response_model=FloorOut, status_code=201)
def create_floor(
    payload: FloorCreate,
    ctx: AuthContext = Depends(require_roles("household_user", "company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    building = db.query(Building).filter(Building.id == payload.building_id, Building.organization_id == ctx.organization_id).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found in organization")
    f = Floor(
        organization_id=ctx.organization_id,
        building_id=payload.building_id,
        name=sanitize_text(payload.name) or "Floor",
        floor_number=payload.floor_number,
    )
    db.add(f)
    db.commit()
    db.refresh(f)
    return f


# --- Departments ---
@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return db.query(Department).filter(Department.organization_id == ctx.organization_id).order_by(Department.id.asc()).all()


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    d = Department(
        organization_id=ctx.organization_id,
        building_id=payload.building_id,
        name=sanitize_text(payload.name) or "Department",
        description=sanitize_text(payload.description),
        monthly_budget_kwh=payload.monthly_budget_kwh,
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return d


@router.delete("/departments/{department_id}", status_code=204)
def delete_department(
    department_id: int,
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    d = db.query(Department).filter(Department.id == department_id, Department.organization_id == ctx.organization_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Department not found")
    db.delete(d)
    db.commit()


# --- Rooms ---
@router.get("/rooms", response_model=List[RoomOut])
def list_rooms(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return db.query(Room).filter(Room.organization_id == ctx.organization_id).order_by(Room.id.asc()).all()


@router.post("/rooms", response_model=RoomOut, status_code=201)
def create_room(
    payload: RoomCreate,
    ctx: AuthContext = Depends(require_roles("household_user", "company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    floor = db.query(Floor).filter(Floor.id == payload.floor_id, Floor.organization_id == ctx.organization_id).first()
    if not floor:
        raise HTTPException(status_code=404, detail="Floor not found in organization")
    r = Room(
        organization_id=ctx.organization_id,
        floor_id=payload.floor_id,
        department_id=payload.department_id,
        name=sanitize_text(payload.name) or "Room",
        room_type=sanitize_text(payload.room_type) or "office",
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


# --- Employees ---
@router.get("/employees", response_model=List[EmployeeOut])
def list_employees(
    ctx: AuthContext = Depends(require_roles("company_admin", "company_employee", "system_admin")),
    db: Session = Depends(get_db),
):
    members = db.query(OrganizationMember).filter(OrganizationMember.organization_id == ctx.organization_id).all()
    depts = {d.id: d.name for d in db.query(Department).filter(Department.organization_id == ctx.organization_id).all()}
    result = []
    for m in members:
        u = db.query(User).filter(User.id == m.user_id).first()
        if not u:
            continue
        result.append(
            EmployeeOut(
                member_id=m.id,
                user_id=u.id,
                email=u.email,
                full_name=u.full_name,
                member_role=m.member_role,
                department_id=m.department_id,
                department_name=depts.get(m.department_id),
                job_title=m.job_title,
                is_active=u.is_active,
                created_at=m.created_at,
            )
        )
    return result


@router.post("/employees", response_model=EmployeeOut, status_code=201)
def add_employee(
    payload: EmployeeInviteRequest,
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    roles = ensure_roles(db)
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            full_name=sanitize_text(payload.full_name) or "Employee",
            hashed_password=hash_password(payload.password),
            role_id=roles[payload.member_role].id,
        )
        db.add(user)
        db.flush()

    existing_member = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.organization_id == ctx.organization_id, OrganizationMember.user_id == user.id)
        .first()
    )
    if existing_member:
        raise HTTPException(status_code=409, detail="User is already a member of this organization")

    member = OrganizationMember(
        organization_id=ctx.organization_id,
        user_id=user.id,
        member_role=payload.member_role,
        department_id=payload.department_id,
        job_title=sanitize_text(payload.job_title),
        is_primary=True,
    )
    db.add(member)
    db.commit()
    db.refresh(member)

    dept_name = None
    if member.department_id:
        d = db.query(Department).filter(Department.id == member.department_id).first()
        dept_name = d.name if d else None

    log_audit(db, "employee.added", "organization_member", user_id=ctx.user.id, organization_id=ctx.organization_id, resource_id=str(member.id))
    return EmployeeOut(
        member_id=member.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        member_role=member.member_role,
        department_id=member.department_id,
        department_name=dept_name,
        job_title=member.job_title,
        is_active=user.is_active,
        created_at=member.created_at,
    )


@router.patch("/employees/{member_id}", response_model=EmployeeOut)
def update_employee(
    member_id: int,
    payload: EmployeeUpdateRequest,
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    member = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.id == member_id, OrganizationMember.organization_id == ctx.organization_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Employee membership not found")
    user = db.query(User).filter(User.id == member.user_id).first()

    if payload.member_role is not None:
        member.member_role = payload.member_role
    if payload.department_id is not None:
        member.department_id = payload.department_id
    if payload.job_title is not None:
        member.job_title = sanitize_text(payload.job_title)
    if payload.is_active is not None and user:
        user.is_active = payload.is_active

    db.commit()
    db.refresh(member)
    dept_name = None
    if member.department_id:
        d = db.query(Department).filter(Department.id == member.department_id).first()
        dept_name = d.name if d else None

    return EmployeeOut(
        member_id=member.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        member_role=member.member_role,
        department_id=member.department_id,
        department_name=dept_name,
        job_title=member.job_title,
        is_active=user.is_active,
        created_at=member.created_at,
    )


@router.delete("/employees/{member_id}", status_code=204)
def remove_employee(
    member_id: int,
    ctx: AuthContext = Depends(require_roles("company_admin", "system_admin")),
    db: Session = Depends(get_db),
):
    member = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.id == member_id, OrganizationMember.organization_id == ctx.organization_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Employee membership not found")
    if member.user_id == ctx.user.id:
        raise HTTPException(status_code=400, detail="Cannot remove yourself from the organization")
    db.delete(member)
    db.commit()
