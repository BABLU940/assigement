from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlmodel import Session, select
from typing import Optional
from datetime import datetime
import redis
import os
from ..db import engine
from ..models import Task, Project, Notification
from ..schemas import TaskCreate
from ..auth import get_current_user

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

router = APIRouter()


def cache_key(user_id: int, params: dict) -> str:
    parts = [f"u:{user_id}"] + [f"{k}:{v}" for k, v in sorted(params.items())]
    return "tasks:" + ":".join(parts)


@router.post("/")
def create_task(project_id: int, data: TaskCreate, user=Depends(get_current_user)):
    with Session(engine) as session:
        proj = session.get(Project, project_id)
        if not proj or proj.owner_id != user.id:
            raise HTTPException(status_code=404, detail="Project not found")
        task = Task(title=data.title, description=data.description, assignee_id=data.assignee_id, due_date=data.due_date, project_id=project_id)
        session.add(task)
        session.commit()
        session.refresh(task)
        # invalidate cache for this user
        keys = redis_client.keys(f"tasks:u:{user.id}*")
        if keys:
            redis_client.delete(*keys)
        return task


@router.get("/")
def list_tasks(status: Optional[str] = Query(None), assignee_id: Optional[int] = Query(None), due_from: Optional[datetime] = Query(None), due_to: Optional[datetime] = Query(None), page: int = 1, per_page: int = 20, user=Depends(get_current_user)):
    params = {"status": status or "", "assignee": assignee_id or "", "from": due_from.isoformat() if due_from else "", "to": due_to.isoformat() if due_to else "", "p": page, "pp": per_page}
    key = cache_key(user.id, params)
    cached = redis_client.get(key)
    if cached:
        return JSONResponse(content={"cached": True, "data": eval(cached)})

    with Session(engine) as session:
        q = select(Task).join(Project).where(Project.owner_id == user.id)
        if status:
            q = q.where(Task.status == status)
        if assignee_id:
            q = q.where(Task.assignee_id == assignee_id)
        if due_from:
            q = q.where(Task.due_date >= due_from)
        if due_to:
            q = q.where(Task.due_date <= due_to)
        results = session.exec(q.offset((page - 1) * per_page).limit(per_page)).all()
        data = [r.dict() for r in results]
        redis_client.set(key, str(data), ex=60)
        return {"cached": False, "data": data}


@router.get("/{task_id}")
def get_task(task_id: int, user=Depends(get_current_user)):
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Not found")
        proj = session.get(Project, task.project_id)
        if proj.owner_id != user.id:
            raise HTTPException(status_code=403, detail="Forbidden")
        return task


@router.put("/{task_id}")
def update_task(task_id: int, data: TaskCreate, user=Depends(get_current_user)):
    from ..worker_jobs import enqueue_notification_for_reassign
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Not found")
        proj = session.get(Project, task.project_id)
        if proj.owner_id != user.id:
            raise HTTPException(status_code=403, detail="Forbidden")
        old_assignee = task.assignee_id
        task.title = data.title
        task.description = data.description
        task.assignee_id = data.assignee_id
        task.due_date = data.due_date
        session.add(task)
        session.commit()
        session.refresh(task)
        # invalidate
        keys = redis_client.keys(f"tasks:u:{user.id}*")
        if keys:
            redis_client.delete(*keys)
        # enqueue notification if reassigned
        if old_assignee != task.assignee_id and task.assignee_id:
            enqueue_notification_for_reassign(task.id, task.assignee_id)
        return task


@router.delete("/{task_id}")
def delete_task(task_id: int, user=Depends(get_current_user)):
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Not found")
        proj = session.get(Project, task.project_id)
        if proj.owner_id != user.id:
            raise HTTPException(status_code=403, detail="Forbidden")
        session.delete(task)
        session.commit()
        keys = redis_client.keys(f"tasks:u:{user.id}*")
        if keys:
            redis_client.delete(*keys)
        return {"ok": True}
