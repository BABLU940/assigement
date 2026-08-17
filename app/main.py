import os
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import Session, select
import redis
from .db import init_db, engine
from .models import User
from .routers import projects, tasks, auth, notifications

app = FastAPI(title="TaskFlow")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


metrics = {"requests": 0, "errors": 0}


@app.middleware("http")
async def add_metrics(request: Request, call_next):
    metrics["requests"] += 1
    try:
        response = await call_next(request)
        return response
    except Exception:
        metrics["errors"] += 1
        raise


@app.get("/metrics")
def get_metrics():
    return metrics


app.include_router(auth.router, prefix="/auth")
app.include_router(projects.router, prefix="/projects")
app.include_router(tasks.router, prefix="/tasks")
app.include_router(notifications.router, prefix="/notifications")
