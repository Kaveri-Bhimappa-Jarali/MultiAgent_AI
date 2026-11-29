from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import admin_cli
from app.api import auth, responses
from app.config import settings
from app.database import Base, get_db
from app.models.incident import Incident
from app.models.response import ResponseAction
from app.models.user import User
from app.services.auth_service import get_password_hash

PASSWORD = "isolated-admin-passphrase-test"


def login(client, username, password=PASSWORD):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_local_admin_decisions_and_session_invalidation(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'lab.db'}", connect_args={"check_same_thread": False})
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(admin_cli, "engine", engine)
    monkeypatch.setattr(admin_cli, "SessionLocal", sessions)
    monkeypatch.setattr(settings, "SOC_DOCKER_LAB", True)

    admin_cli.configure_admin(PASSWORD)
    with pytest.raises(ValueError, match="already exists"):
        admin_cli.configure_admin(PASSWORD)
    with sessions.begin() as db:
        db.add(User(username="analyst", email="analyst@test.invalid", hashed_password=get_password_hash(PASSWORD),
                    role="SOC Analyst", credential_managed=True))
        now = datetime.now(timezone.utc)
        db.add(Incident(incident_id="INC-TEST", title="Fixture incident", description="Test evidence",
                        first_seen=now, last_seen=now))
        db.flush()
        for identity in ("ACT-APPROVE", "ACT-DENY", "ACT-LEGACY"):
            db.add(ResponseAction(action_id=identity, incident_id="INC-TEST", action_type="BLOCK_IP",
                                  target_type="IP", target_value="192.0.2.4", reason="Test",
                                  expected_effect="Test effect", status="PENDING_APPROVAL"))

    def database():
        with sessions() as db:
            yield db

    app = FastAPI()
    app.dependency_overrides[get_db] = database
    app.include_router(auth.router, prefix="/api")
    app.include_router(responses.router, prefix="/api")
    with TestClient(app) as client:
        admin = login(client, "admin")
        analyst = login(client, "analyst")
        assert client.get("/api/auth/me", headers=admin).json()["role"] == "SOC Admin"
        assert client.post("/api/responses/ACT-APPROVE/approve", headers=analyst).status_code == 403
        assert client.post("/api/responses/ACT-DENY/deny", headers=analyst).status_code == 403
        approved = client.post("/api/responses/ACT-APPROVE/approve", headers=admin, json={"reason": "Reviewed evidence"})
        assert approved.json()["status"] == "APPROVED"
        assert approved.json()["executed_at"] is None
        assert client.post("/api/responses/ACT-APPROVE/deny", headers=admin).status_code == 409
        assert client.post("/api/responses/ACT-APPROVE/execute", headers=admin, json={"dry_run": False}).status_code == 409
        denied = client.post("/api/responses/ACT-DENY/deny", headers=admin, json={"reason": "Insufficient data"})
        assert denied.json()["status"] == "DENIED"
        assert client.post("/api/responses/ACT-DENY/deny", headers=admin).status_code == 409
        assert client.post("/api/responses/ACT-LEGACY/allow", headers=admin).json()["status"] == "APPROVED"
        assert client.get("/api/responses/ACT-DENY/history", headers=admin).json()[0]["reason"] == "Insufficient data"
        assert client.post("/api/auth/logout", headers=admin).status_code == 200
        assert client.get("/api/auth/me", headers=admin).status_code == 401
        before_recovery = login(client, "admin")
        admin_cli.configure_admin(PASSWORD + "-rotated", recover=True)
        assert client.get("/api/auth/me", headers=before_recovery).status_code == 401
        assert client.get("/api/auth/me", headers=login(client, "admin", PASSWORD + "-rotated")).status_code == 200
