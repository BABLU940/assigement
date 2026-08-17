# TaskFlow — Backend Take-Home

Quickstart:

1. Build and run with Docker Compose:

```bash
docker-compose up --build
```

2. The API is available at `http://localhost:8000`.

Notes:
- FastAPI app in `app/`.
- Background worker uses RQ + Redis; a periodic script enqueues overdue checks.
- PostgreSQL used in docker-compose; local default falls back to SQLite for quick tests.

Tradeoffs & what I'd do with more time:
- Add migrations (Alembic) and stronger tests.
- Use RQ scheduler for robust recurring jobs.
- Add more granular cache invalidation and tag-based keys.
