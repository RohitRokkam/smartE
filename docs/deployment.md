# Deployment Guide

## Production Checklist
1. Set a strong random `SECRET_KEY` in `.env`.
2. Point `DATABASE_URL` to a managed PostgreSQL instance (`postgresql+psycopg://user:pass@host:5432/smart_energy`).
3. Set `CORS_ORIGINS` to your exact frontend domain(s).
4. Set `GROQ_API_KEY` on the backend only (never expose it in `VITE_*` variables).
5. Run database migrations before starting workers:
   ```bash
   alembic upgrade head
   ```
6. Start with Docker Compose:
   ```bash
   docker compose up -d --build
   ```
