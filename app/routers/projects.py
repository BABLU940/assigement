from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from ..db import engine
from ..models import Project
from ..schemas import ProjectCreate
from ..auth import get_current_user

router = APIRouter()


@router.post("/")
def create_project(data: ProjectCreate, user=Depends(get_current_user)):
    with Session(engine) as session:
        proj = Project(name=data.name, owner_id=user.id)
        session.add(proj)
        session.commit()
        session.refresh(proj)
        return proj


@router.get("/")
def list_projects(user=Depends(get_current_user)):
    with Session(engine) as session:
        return session.exec(select(Project).where(Project.owner_id == user.id)).all()


@router.get("/{project_id}")
def get_project(project_id: int, user=Depends(get_current_user)):
    with Session(engine) as session:
        proj = session.get(Project, project_id)
        if not proj or proj.owner_id != user.id:
            raise HTTPException(status_code=404, detail="Not found")
        return proj


@router.put("/{project_id}")
def update_project(project_id: int, data: ProjectCreate, user=Depends(get_current_user)):
    with Session(engine) as session:
        proj = session.get(Project, project_id)
        if not proj or proj.owner_id != user.id:
            raise HTTPException(status_code=404, detail="Not found")
        proj.name = data.name
        session.add(proj)
        session.commit()
        session.refresh(proj)
        return proj


@router.delete("/{project_id}")
def delete_project(project_id: int, user=Depends(get_current_user)):
    with Session(engine) as session:
        proj = session.get(Project, project_id)
        if not proj or proj.owner_id != user.id:
            raise HTTPException(status_code=404, detail="Not found")
        session.delete(proj)
        session.commit()
        return {"ok": True}
