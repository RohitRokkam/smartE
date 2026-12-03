# Smart Energy Management System (SmartE)

AI-Powered Intelligent Energy Monitoring, Prediction, and Optimization Platform for residential households, small businesses, offices, commercial buildings, large companies, and industrial facilities.

## Key Features

- **Smart Dashboard**: Real-time & simulated power draw, daily/weekly/monthly usage, deterministic bill estimate, savings potential, carbon emissions estimate, efficiency score (0–100), and interactive Recharts visualizations.
- **Appliance Management**: Full CRUD across 9 categories (Air conditioners, Fans, Refrigerators, Lights, Computers, Washing machines, Water heaters, Motors, Other appliances) with rated power, daily hours, standby draw, and efficiency grades (`A+`–`D`).
- **Energy Monitoring & IoT Architecture**: Hourly, daily, weekly, monthly, and yearly views. Clearly distinguishes simulated telemetry (`is_simulated=true`) from live smart-meter/MQTT sensor readings (`is_simulated=false`).
- **ML Forecasting & Anomaly Detection**: Scikit-learn `LinearRegression` 30-day consumption/bill prediction with 90% uncertainty intervals and `IsolationForest` anomaly detection.
- **8-Agent LangGraph AI Assistant**:
  1. Main Orchestrator Agent
  2. Energy Analyst Agent
  3. Anomaly Detection Agent
  4. Energy Prediction Agent
  5. Energy Saving Advisor Agent
  6. Billing Consultant Agent
  7. Company Intelligence Agent
  8. Report Generation Agent
  Uses Groq / configurable OpenAI-compatible LLM when `GROQ_API_KEY` is set, with a deterministic, database-grounded fallback when no external key is configured.
- **Company & Multi-Organization Management**: Multi-tenant isolation across buildings, floors, departments, rooms, employee RBAC (`household_user`, `company_admin`, `company_employee`, `system_admin`), and facility budgets.
- **Deterministic Billing & Tariff Engine**: Configurable standard/peak rates, fixed charges, additional charges, taxes, bill history, and period comparisons.
- **Reports & Exports**: Daily, weekly, monthly, yearly, appliance, department, company, and savings reports exportable as **PDF** and **CSV**.

---

## Quick Start (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` in the project root (or `backend/.env`):
```powershell
Copy-Item .env.example .env
```
- Local development defaults to SQLite (`DATABASE_URL=sqlite:///./smart_energy.db`) automatically.
- To enable live Groq LLM synthesis, set `GROQ_API_KEY=<your-groq-api-key>` in `.env`. Without it, the multi-agent system automatically runs in deterministic fallback mode using your authorized database telemetry.

### 2. Backend Setup & Run
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```
- Swagger API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### 3. Frontend Setup & Run
```powershell
cd frontend
npm install
npm run dev
```
- Web App: `http://localhost:5173`

### 4. Demo Accounts (Seeded Automatically on First Start)
All demo accounts use password `SmartEnergy123!`:
- **Household User:** `home@example.com`
- **Company Admin:** `admin@apextech.example.com`
- **Company Employee:** `employee@apextech.example.com`
- **System Administrator:** `sysadmin@example.com`

### 5. Run Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### 6. Production Docker Compose (PostgreSQL + FastAPI + Nginx)
```powershell
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
