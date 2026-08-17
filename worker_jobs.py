import os
import redis
from rq import Queue
from typing import Optional
from sqlmodel import Session, select
from app.db import engine
from app.models import Task, Notification

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_conn = redis.from_url(REDIS_URL)
q = Queue(connection=redis_conn)


def create_notification(user_id: int, task_id: int, message: str):
    with Session(engine) as session:
        n = Notification(user_id=user_id, task_id=task_id, message=message)
        session.add(n)
        session.commit()


def enqueue_notification_for_reassign(task_id: int, new_assignee: int):
    q.enqueue(create_notification, new_assignee, task_id, f"You were assigned task {task_id}")


def check_overdue_and_enqueue():
    with Session(engine) as session:
        now = __import__('datetime').datetime.utcnow()
        qrs = session.exec(select(Task).where(Task.due_date != None, Task.due_date < now, Task.status != 'done')).all()
        for t in qrs:
            if t.assignee_id:
                q.enqueue(create_notification, t.assignee_id, t.id, f"Task {t.id} is overdue")
