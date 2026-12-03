# API Reference Summary

Interactive OpenAPI / Swagger documentation is served automatically at `/docs` when the backend is running.

## Endpoint Groups (`/api/v1`)
- `/auth`: `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `POST /forgot-password`, `POST /reset-password`, `GET /me`
- `/users`: `PUT /profile`, `GET ""` (system_admin), `PATCH /{user_id}/status`
- `/organizations`: `GET /mine`, `GET /current`, `POST ""`, `PUT /current`, `GET /analytics`, CRUD `/buildings`, `/floors`, `/departments`, `/rooms`, `/employees`
- `/appliances`: `GET /categories`, `GET ""`, `POST ""`, `PUT /{id}`, `DELETE /{id}`
- `/readings`: `GET ""`, `POST ""`, `POST /simulate-pulse`
- `/analytics`: `GET /dashboard`, `GET /monitoring`, `GET /anomalies`, `GET /forecast`, `GET /insights`
- `/agents`: `POST /chat`, `GET /conversations`, `GET /conversations/{id}/messages`, `DELETE /conversations/{id}`
- `/billing`: `GET /tariff`, `PUT /tariff`, `POST /calculate`, `GET /bills`, `PATCH /bills/{id}/status`
- `/alerts`: `GET ""`, `POST /evaluate`, `PATCH /{id}/resolve`
- `/notifications`: `GET ""`, `PATCH /{id}/read`, `POST /read-all`
- `/reports`: `GET ""`, `POST /generate`, `GET /{id}/export/csv`, `GET /{id}/export/pdf`
- `/settings`: `GET /recommendations`, `POST /recommendations/refresh`, `PATCH /recommendations/{id}/status`, `GET /system`, `GET /audit-logs`
