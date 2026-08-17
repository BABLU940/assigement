from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from ..db import engine
from ..models import Notification
from ..auth import get_current_user

router = APIRouter()


@router.get("/")
def list_notifications(user=Depends(get_current_user)):
    with Session(engine) as session:
        return session.exec(select(Notification).where(Notification.user_id == user.id)).all()
