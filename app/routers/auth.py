from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from ..db import engine
from ..models import User
from ..schemas import Token, UserCreate
from ..auth import hash_password, verify_password, create_access_token

router = APIRouter()


@router.post("/signup")
def signup(user: UserCreate):
    with Session(engine) as session:
        existing = session.exec(select(User).where(User.email == user.email)).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email exists")
        db_user = User(email=user.email, hashed_password=hash_password(user.password))
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
        token = create_access_token({"sub": str(db_user.id)})
        return Token(access_token=token)


@router.post("/token")
def token(form_data: OAuth2PasswordRequestForm = Depends()):
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == form_data.username)).first()
        if not user or not verify_password(form_data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        token = create_access_token({"sub": str(user.id)})
        return Token(access_token=token)
