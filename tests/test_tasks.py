import pytest
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_signup_and_project_task_flow():
    # signup
    r = client.post("/auth/signup", json={"email": "a@example.com", "password": "pass123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # create project
    r = client.post("/projects/", json={"name": "p1"}, headers=headers)
    assert r.status_code == 200
    pid = r.json()["id"]

    # create task
    r = client.post(f"/tasks/?project_id={pid}", json={"title": "t1"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["title"] == "t1"
