# Multi-Agent AI Architecture (`backend/app/agents/`)

The AI Energy Assistant runs a LangGraph `StateGraph` (`graph.py`) backed by parameterized, organization-scoped Python tools (`tools.py`). Raw SQL execution is strictly prohibited.

## Specialized Agents
1. **Main Orchestrator Agent**: Classifies user intent and routes to one or more domain specialists.
2. **Energy Analyst Agent**: Aggregates daily/weekly/monthly consumption, week-over-week trends, and top-consuming appliances.
3. **Anomaly Detection Agent**: Runs Scikit-learn `IsolationForest` + z-score spike detection and summarizes active alerts.
4. **Energy Prediction Agent**: Runs `LinearRegression` forecasting with 90% confidence intervals and estimated next-month billing.
5. **Energy Saving Advisor Agent**: Ranks active optimization actions and total kWh/cost savings potential.
6. **Billing Consultant Agent**: Compares recent bills, breaks down peak vs. off-peak tariffs, and explains cost changes.
7. **Company Intelligence Agent**: Compares buildings and departments against energy budgets.
8. **Report Generation Agent**: Persists a new report record in `reports` and prepares it for CSV/PDF export.

## Provider & Fallback Modes
- When `GROQ_API_KEY` is configured in `.env`, the response synthesizer calls the configured LLM provider (`LLM_BASE_URL`, default Groq OpenAI-compatible API) using strictly the authorized JSON telemetry.
- When no API key is set or the external provider is unreachable, the synthesizer automatically produces a structured deterministic response from the verified agent outputs.
