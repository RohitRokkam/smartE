# System Architecture

## Overview
SmartE uses a decoupled three-tier architecture:
1. **Frontend (`frontend/`)**: React 18, Vite, Tailwind CSS (light & dark themes), Framer Motion, Recharts, Lucide icons, and React Router v6.
2. **Backend (`backend/`)**: FastAPI REST API (`/api/v1/*`), SQLAlchemy 2.0 ORM, Alembic migrations, JWT authentication, Bcrypt password hashing, per-IP sliding-window rate limiting, and ReportLab PDF generation.
3. **Database**: PostgreSQL in production (`docker-compose.yml`), with zero-setup SQLite fallback for local development.

## Multi-Tenant Data Isolation
Every organization-owned table (`appliances`, `energy_readings`, `consumption_records`, `electricity_tariffs`, `bills`, `alerts`, `notifications`, `recommendations`, `reports`, `conversations`, `buildings`, `floors`, `departments`, `rooms`) carries an indexed `organization_id` foreign key.
All authenticated requests resolve an `AuthContext` via `get_auth_context`, verifying membership in `organization_members` (or `system_admin` role) before returning or mutating any record.

## Simulated vs. Live IoT Telemetry
`energy_readings` includes `is_simulated` (boolean) and `source_type` (`simulated_iot`, `smart_meter`, `mqtt_sensor`).
External smart meters or MQTT bridges can push live telemetry to `POST /api/v1/readings` with `is_simulated: false`, and the UI explicitly labels simulated vs. live sensor streams.
