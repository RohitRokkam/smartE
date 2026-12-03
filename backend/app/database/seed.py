from datetime import datetime, timedelta, timezone
import json
import math
import random
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Alert,
    Appliance,
    AuditLog,
    Bill,
    Building,
    ConsumptionRecord,
    Department,
    ElectricityTariff,
    EnergyReading,
    Floor,
    Notification,
    Organization,
    OrganizationMember,
    Recommendation,
    Report,
    Role,
    Room,
    User,
)


ROLE_DEFINITIONS = [
    ("household_user", "Residential household account with personal monitoring and billing"),
    ("company_admin", "Organization administrator managing buildings, departments, employees, and budgets"),
    ("company_employee", "Organization member with authorized view access to assigned facility metrics"),
    ("system_admin", "Platform-wide administrator with governance and multi-org oversight"),
]


def ensure_roles(db: Session) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for name, desc in ROLE_DEFINITIONS:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            db.flush()
        roles[name] = role
    return roles


def generate_simulated_readings_for_org(
    db: Session,
    org_id: int,
    appliances: list[Appliance],
    days: int = 35,
    rate_per_kwh: float = 0.16,
) -> None:
    """Create deterministic-yet-realistic hourly/3-hour simulated IoT readings and daily summaries."""
    rng = random.Random(42 + org_id)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start_dt = now - timedelta(days=days)

    daily_totals: dict[str, dict[str, float]] = {}

    # Sample every 3 hours for 35 days (~280 points per appliance -> fast & rich)
    step_hours = 3
    total_steps = (days * 24) // step_hours

    for step in range(total_steps + 1):
        ts = start_dt + timedelta(hours=step * step_hours)
        hour = ts.hour
        is_peak = 17 <= hour <= 21 or 10 <= hour <= 13
        day_key = ts.strftime("%Y-%m-%d")
        if day_key not in daily_totals:
            daily_totals[day_key] = {"kwh": 0.0, "peak_kw": 0.0, "off_peak_kwh": 0.0}

        for idx, app in enumerate(appliances):
            # Realistic duty cycle by category and time of day
            base_kw = app.rated_power_watts / 1000.0
            duty = app.daily_operating_hours / 24.0
            if app.category in ("Air conditioners", "Fans"):
                time_factor = 1.35 if 12 <= hour <= 22 else 0.45
            elif app.category in ("Lights",):
                time_factor = 1.6 if (hour >= 18 or hour <= 6) else 0.2
            elif app.category in ("Computers", "Motors"):
                time_factor = 1.4 if 8 <= hour <= 18 else 0.25
            elif app.category == "Refrigerators":
                time_factor = 0.9 + 0.2 * math.sin(hour / 3.0)
            else:
                time_factor = 1.1 if 7 <= hour <= 22 else 0.3

            noise = rng.uniform(0.82, 1.18)
            # Inject an intentional anomaly spike on day 33 afternoon for the first high-load appliance
            anomaly_multiplier = 2.65 if (step == total_steps - 6 and idx == 0) else 1.0

            power_kw = round(max(0.01, base_kw * duty * time_factor * noise * anomaly_multiplier), 3)
            energy_kwh = round(power_kw * step_hours, 3)

            reading = EnergyReading(
                organization_id=org_id,
                appliance_id=app.id,
                building_id=app.building_id,
                department_id=app.department_id,
                recorded_at=ts,
                power_kw=power_kw,
                energy_kwh=energy_kwh,
                voltage=round(229.0 + rng.uniform(-3.0, 3.0), 1),
                current_amps=round((power_kw * 1000.0) / 230.0, 2),
                power_factor=round(rng.uniform(0.91, 0.98), 2),
                is_peak_hour=is_peak,
                is_simulated=True,
                source_type="simulated_iot",
                sensor_id=f"SIM-{org_id}-{app.id}",
            )
            db.add(reading)

            daily_totals[day_key]["kwh"] += energy_kwh
            daily_totals[day_key]["peak_kw"] = max(daily_totals[day_key]["peak_kw"], power_kw)
            if not is_peak:
                daily_totals[day_key]["off_peak_kwh"] += energy_kwh

    for day_key, agg in sorted(daily_totals.items()):
        p_start = datetime.strptime(day_key, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        p_end = p_start + timedelta(days=1) - timedelta(seconds=1)
        total_kwh = round(agg["kwh"], 2)
        db.add(
            ConsumptionRecord(
                organization_id=org_id,
                period_type="daily",
                period_start=p_start,
                period_end=p_end,
                total_kwh=total_kwh,
                peak_kw=round(agg["peak_kw"], 2),
                off_peak_kwh=round(agg["off_peak_kwh"], 2),
                estimated_cost=round(total_kwh * rate_per_kwh, 2),
                carbon_kg=round(total_kwh * 0.41, 2),
                is_simulated=True,
            )
        )


def seed_database(db: Session) -> None:
    """Populate initial roles, demo organizations, users, appliances, readings, bills, and insights if empty."""
    roles = ensure_roles(db)

    if db.query(User).count() > 0:
        db.commit()
        return

    # 1. Organizations
    home_org = Organization(
        name="GreenVilla Residence",
        org_type="household",
        industry="Residential",
        address="42 Indiranagar, Bengaluru, KA",
        monthly_budget_kwh=950.0,
        monthly_budget_cost=7500.0,
        currency="INR",
    )
    corp_org = Organization(
        name="Apex Tech & Manufacturing",
        org_type="enterprise",
        industry="Commercial & Industrial",
        address="800 HITEC City Parkway, Hyderabad, TS",
        monthly_budget_kwh=18000.0,
        monthly_budget_cost=165000.0,
        currency="INR",
    )
    db.add_all([home_org, corp_org])
    db.flush()

    # 2. Users (demo accounts for quick evaluation)
    household_user = User(
        email="home@example.com",
        full_name="Maya Patel",
        hashed_password=hash_password("SmartEnergy123!"),
        role_id=roles["household_user"].id,
        phone="+1-555-0101",
    )
    company_admin = User(
        email="admin@apextech.example.com",
        full_name="Liam Chen",
        hashed_password=hash_password("SmartEnergy123!"),
        role_id=roles["company_admin"].id,
        phone="+1-555-0202",
    )
    company_employee = User(
        email="employee@apextech.example.com",
        full_name="Sofia Alvarez",
        hashed_password=hash_password("SmartEnergy123!"),
        role_id=roles["company_employee"].id,
        phone="+1-555-0203",
    )
    system_admin = User(
        email="sysadmin@example.com",
        full_name="Jordan Vance",
        hashed_password=hash_password("SmartEnergy123!"),
        role_id=roles["system_admin"].id,
        phone="+1-555-0999",
    )
    db.add_all([household_user, company_admin, company_employee, system_admin])
    db.flush()

    # 3. Organization hierarchy for Apex Tech
    hq_building = Building(
        organization_id=corp_org.id,
        name="HQ Tower A",
        code="HQ-A",
        address="800 Innovation Parkway",
        area_sqft=42000.0,
        energy_budget_kwh=11000.0,
    )
    plant_building = Building(
        organization_id=corp_org.id,
        name="Assembly Plant B",
        code="PLT-B",
        address="820 Innovation Parkway",
        area_sqft=28000.0,
        energy_budget_kwh=7000.0,
    )
    db.add_all([hq_building, plant_building])
    db.flush()

    floor_1 = Floor(organization_id=corp_org.id, building_id=hq_building.id, name="Ground Floor", floor_number=1)
    floor_2 = Floor(organization_id=corp_org.id, building_id=hq_building.id, name="Engineering Level 2", floor_number=2)
    plant_floor = Floor(organization_id=corp_org.id, building_id=plant_building.id, name="Production Floor", floor_number=1)
    db.add_all([floor_1, floor_2, plant_floor])
    db.flush()

    dept_eng = Department(
        organization_id=corp_org.id,
        building_id=hq_building.id,
        name="Engineering & Server Lab",
        description="R&D workstations, test racks, and cooling units",
        monthly_budget_kwh=6500.0,
    )
    dept_ops = Department(
        organization_id=corp_org.id,
        building_id=plant_building.id,
        name="Manufacturing Operations",
        description="Industrial motors, compressors, and HVAC",
        monthly_budget_kwh=7500.0,
    )
    dept_admin = Department(
        organization_id=corp_org.id,
        building_id=hq_building.id,
        name="Corporate Offices",
        description="Executive suites, meeting rooms, and lighting",
        monthly_budget_kwh=4000.0,
    )
    db.add_all([dept_eng, dept_ops, dept_admin])
    db.flush()

    room_lab = Room(organization_id=corp_org.id, floor_id=floor_2.id, department_id=dept_eng.id, name="Lab 201", room_type="server_lab")
    room_office = Room(organization_id=corp_org.id, floor_id=floor_1.id, department_id=dept_admin.id, name="Suite 104", room_type="office")
    room_bay = Room(organization_id=corp_org.id, floor_id=plant_floor.id, department_id=dept_ops.id, name="Assembly Bay 1", room_type="industrial")
    db.add_all([room_lab, room_office, room_bay])
    db.flush()

    # Household single building/room for clean structure
    home_building = Building(organization_id=home_org.id, name="Main Home", code="HOME-1", area_sqft=2200.0, energy_budget_kwh=950.0)
    db.add(home_building)
    db.flush()
    home_floor = Floor(organization_id=home_org.id, building_id=home_building.id, name="Main Level", floor_number=1)
    db.add(home_floor)
    db.flush()
    home_room = Room(organization_id=home_org.id, floor_id=home_floor.id, name="Living & Kitchen", room_type="residential")
    db.add(home_room)
    db.flush()

    # 4. Memberships
    db.add_all(
        [
            OrganizationMember(organization_id=home_org.id, user_id=household_user.id, member_role="household_user", job_title="Homeowner"),
            OrganizationMember(organization_id=corp_org.id, user_id=company_admin.id, member_role="company_admin", department_id=dept_admin.id, job_title="Facilities Director"),
            OrganizationMember(organization_id=corp_org.id, user_id=company_employee.id, member_role="company_employee", department_id=dept_eng.id, job_title="Energy Operations Analyst"),
            OrganizationMember(organization_id=corp_org.id, user_id=system_admin.id, member_role="system_admin", job_title="Platform Administrator"),
        ]
    )

    # 5. Appliances
    home_appliances = [
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="Living Room Split AC", category="Air conditioners", rated_power_watts=1800, daily_operating_hours=7.5, efficiency_rating="B", standby_watts=6.0),
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="Smart Inverter Refrigerator", category="Refrigerators", rated_power_watts=220, daily_operating_hours=24.0, efficiency_rating="A+", standby_watts=0.0),
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="Electric Water Heater", category="Water heaters", rated_power_watts=2400, daily_operating_hours=2.0, efficiency_rating="C", standby_watts=8.0),
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="Front-Load Washer", category="Washing machines", rated_power_watts=900, daily_operating_hours=1.5, efficiency_rating="A", standby_watts=3.0),
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="Home Office Workstation", category="Computers", rated_power_watts=320, daily_operating_hours=8.0, efficiency_rating="A", standby_watts=12.0),
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="LED Ceiling Lighting", category="Lights", rated_power_watts=180, daily_operating_hours=6.0, efficiency_rating="A+", standby_watts=0.0),
        Appliance(organization_id=home_org.id, user_id=household_user.id, building_id=home_building.id, floor_id=home_floor.id, room_id=home_room.id, name="Bedroom Ceiling Fans (x3)", category="Fans", rated_power_watts=210, daily_operating_hours=10.0, efficiency_rating="A", standby_watts=1.5),
    ]

    corp_appliances = [
        Appliance(organization_id=corp_org.id, user_id=company_admin.id, building_id=hq_building.id, floor_id=floor_2.id, department_id=dept_eng.id, room_id=room_lab.id, name="Server Room Precision Chiller", category="Air conditioners", rated_power_watts=9500, daily_operating_hours=18.0, efficiency_rating="B", standby_watts=45.0),
        Appliance(organization_id=corp_org.id, user_id=company_admin.id, building_id=hq_building.id, floor_id=floor_2.id, department_id=dept_eng.id, room_id=room_lab.id, name="Engineering Compute Cluster", category="Computers", rated_power_watts=6200, daily_operating_hours=20.0, efficiency_rating="A", standby_watts=120.0),
        Appliance(organization_id=corp_org.id, user_id=company_admin.id, building_id=plant_building.id, floor_id=plant_floor.id, department_id=dept_ops.id, room_id=room_bay.id, name="CNC Conveyor Drive Motor", category="Motors", rated_power_watts=11000, daily_operating_hours=12.0, efficiency_rating="C", standby_watts=60.0),
        Appliance(organization_id=corp_org.id, user_id=company_admin.id, building_id=plant_building.id, floor_id=plant_floor.id, department_id=dept_ops.id, room_id=room_bay.id, name="Plant Air Compressor", category="Motors", rated_power_watts=7500, daily_operating_hours=10.0, efficiency_rating="C", standby_watts=35.0),
        Appliance(organization_id=corp_org.id, user_id=company_admin.id, building_id=hq_building.id, floor_id=floor_1.id, department_id=dept_admin.id, room_id=room_office.id, name="HQ Floor 1 Lighting Grid", category="Lights", rated_power_watts=2100, daily_operating_hours=11.0, efficiency_rating="A", standby_watts=10.0),
        Appliance(organization_id=corp_org.id, user_id=company_admin.id, building_id=hq_building.id, floor_id=floor_1.id, department_id=dept_admin.id, room_id=room_office.id, name="Lobby HVAC Zone Unit", category="Air conditioners", rated_power_watts=5400, daily_operating_hours=11.0, efficiency_rating="B", standby_watts=20.0),
    ]
    db.add_all(home_appliances + corp_appliances)
    db.flush()

    # 6. Tariffs
    home_tariff = ElectricityTariff(
        organization_id=home_org.id,
        name="Residential Time-of-Use (INR)",
        rate_per_kwh=7.5,
        peak_rate_per_kwh=10.5,
        fixed_monthly_charge=150.0,
        tax_percent=5.0,
        additional_charges=50.0,
        currency="INR",
    )
    corp_tariff = ElectricityTariff(
        organization_id=corp_org.id,
        name="Commercial Demand Tariff (INR)",
        rate_per_kwh=8.0,
        peak_rate_per_kwh=11.5,
        fixed_monthly_charge=1500.0,
        tax_percent=5.0,
        additional_charges=450.0,
        currency="INR",
    )
    db.add_all([home_tariff, corp_tariff])
    db.flush()

    # 7. Simulated IoT Readings & Daily Consumption Records
    generate_simulated_readings_for_org(db, home_org.id, home_appliances, days=35, rate_per_kwh=7.5)
    generate_simulated_readings_for_org(db, corp_org.id, corp_appliances, days=35, rate_per_kwh=8.0)

    # 8. Bills (Previous & Current Month)
    now = datetime.now(timezone.utc)
    prev_month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    curr_month = now.strftime("%Y-%m")

    db.add_all(
        [
            Bill(
                organization_id=home_org.id,
                tariff_id=home_tariff.id,
                billing_month=prev_month,
                total_kwh=682.5,
                peak_kwh=215.0,
                off_peak_kwh=467.5,
                energy_charge=5763.75,
                fixed_charge=150.0,
                additional_charges=50.0,
                tax_amount=298.19,
                total_amount=6261.94,
                status="paid",
                is_predicted=False,
            ),
            Bill(
                organization_id=home_org.id,
                tariff_id=home_tariff.id,
                billing_month=curr_month,
                total_kwh=724.0,
                peak_kwh=238.0,
                off_peak_kwh=486.0,
                energy_charge=6144.0,
                fixed_charge=150.0,
                additional_charges=50.0,
                tax_amount=317.2,
                total_amount=6661.2,
                previous_bill_amount=6261.94,
                status="estimated",
                is_predicted=True,
            ),
            Bill(
                organization_id=corp_org.id,
                tariff_id=corp_tariff.id,
                billing_month=prev_month,
                total_kwh=14620.0,
                peak_kwh=5200.0,
                off_peak_kwh=9420.0,
                energy_charge=135160.0,
                fixed_charge=1500.0,
                additional_charges=450.0,
                tax_amount=6855.5,
                total_amount=143965.5,
                status="paid",
                is_predicted=False,
            ),
            Bill(
                organization_id=corp_org.id,
                tariff_id=corp_tariff.id,
                billing_month=curr_month,
                total_kwh=15380.0,
                peak_kwh=5610.0,
                off_peak_kwh=9770.0,
                energy_charge=142675.0,
                fixed_charge=1500.0,
                additional_charges=450.0,
                tax_amount=7231.25,
                total_amount=151856.25,
                previous_bill_amount=143965.5,
                status="estimated",
                is_predicted=True,
            ),
        ]
    )

    # 9. Alerts & Notifications
    home_alert = Alert(
        organization_id=home_org.id,
        appliance_id=home_appliances[0].id,
        alert_type="anomaly",
        severity="warning",
        title="Unusual Peak Spike on Living Room Split AC",
        message="Simulated sensor detected power draw 2.6x above baseline during peak tariff hours.",
        metric_value=3.18,
        threshold_value=1.80,
    )
    corp_alert = Alert(
        organization_id=corp_org.id,
        appliance_id=corp_appliances[2].id,
        alert_type="peak_usage",
        severity="critical",
        title="Manufacturing Motor Peak Demand Surge",
        message="CNC Conveyor Drive Motor exceeded normal operating threshold during peak billing window.",
        metric_value=14.6,
        threshold_value=11.0,
    )
    db.add_all([home_alert, corp_alert])
    db.flush()

    db.add_all(
        [
            Notification(
                organization_id=home_org.id,
                user_id=household_user.id,
                alert_id=home_alert.id,
                title=home_alert.title,
                body=home_alert.message,
                channel="in_app",
            ),
            Notification(
                organization_id=corp_org.id,
                user_id=company_admin.id,
                alert_id=corp_alert.id,
                title=corp_alert.title,
                body=corp_alert.message,
                channel="in_app",
            ),
        ]
    )

    # 10. Recommendations
    db.add_all(
        [
            Recommendation(
                organization_id=home_org.id,
                appliance_id=home_appliances[0].id,
                category="HVAC Optimization",
                priority="high",
                title="Pre-cool living room before 5 PM peak tariff",
                description="Shifting 2 hours of AC runtime from 17:00-21:00 peak window to off-peak hours reduces peak energy charges.",
                estimated_monthly_kwh_savings=42.0,
                estimated_monthly_cost_savings=441.0,
            ),
            Recommendation(
                organization_id=home_org.id,
                appliance_id=home_appliances[2].id,
                category="Water Heating",
                priority="medium",
                title="Install smart timer on Electric Water Heater",
                description="Scheduling water heater cycles to morning and evening windows eliminates standby thermal losses.",
                estimated_monthly_kwh_savings=28.0,
                estimated_monthly_cost_savings=210.0,
            ),
            Recommendation(
                organization_id=corp_org.id,
                appliance_id=corp_appliances[2].id,
                category="Industrial Motors",
                priority="high",
                title="Add Variable Frequency Drive (VFD) to CNC Motor",
                description="Replacing fixed-speed operation with VFD control trims idle motor draw by 18-22%.",
                estimated_monthly_kwh_savings=640.0,
                estimated_monthly_cost_savings=5120.0,
            ),
            Recommendation(
                organization_id=corp_org.id,
                appliance_id=corp_appliances[1].id,
                category="Standby Reduction",
                priority="medium",
                title="Enable automated sleep policy on idle lab workstations",
                description="Reduces overnight phantom load across Engineering & Server Lab.",
                estimated_monthly_kwh_savings=310.0,
                estimated_monthly_cost_savings=2480.0,
            ),
        ]
    )

    # 11. Sample Report & Audit Log
    db.add(
        Report(
            organization_id=home_org.id,
            created_by_user_id=household_user.id,
            report_type="monthly",
            title=f"Monthly Energy Summary ({curr_month})",
            period_label=curr_month,
            summary_json=json.dumps({"total_kwh": 724.0, "estimated_bill": 6661.2, "efficiency_score": 81, "is_simulated": True}),
            file_format="json",
        )
    )
    db.add(
        AuditLog(
            organization_id=corp_org.id,
            user_id=company_admin.id,
            action="seed.initialized",
            resource_type="system",
            details_json=json.dumps({"message": "Initial demo workspace provisioned"}),
        )
    )

    db.commit()
