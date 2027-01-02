"""Shared Pytest fixtures for isolated database, FastAPI TestClient, and RBAC users."""

import os
from pathlib import Path
from typing import Dict, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["APP_ENV"] = "test"

from app.core.config import settings
from app.database.base import Base
from app.database.seed import DEMO_PASSWORD, seed_demo_banking_data
from app.database.session import get_db
from app.main import app


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _enable_fks(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def seeded_session_factory(test_engine, tmp_path_factory):
    settings.UPLOAD_DIR = str(tmp_path_factory.mktemp("uploads"))
    settings.ML_MODEL_REGISTRY_DIR = str(tmp_path_factory.mktemp("ml_artifacts"))
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autocommit=False, autoflush=False, expire_on_commit=False
    )
    db = TestingSessionLocal()
    try:
        seed_demo_banking_data(db)
    finally:
        db.close()
    return TestingSessionLocal


@pytest.fixture()
def db_session(seeded_session_factory) -> Generator[Session, None, None]:
    db = seeded_session_factory()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture()
def client(seeded_session_factory) -> Generator[TestClient, None, None]:
    def _override_get_db():
        db = seeded_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def auth_headers(seeded_session_factory) -> Dict[str, Dict[str, str]]:
    """Provide Bearer headers for all 8 RBAC roles (cached per test session)."""
    def _override_get_db():
        db = seeded_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    tokens: Dict[str, Dict[str, str]] = {}
    with TestClient(app) as tc:
        for uname in [
            "superadmin",
            "bankadmin",
            "riskmanager",
            "loanofficer",
            "loanofficer_del",
            "creditanalyst",
            "fraudinvestigator",
            "auditor",
            "executive",
        ]:
            resp = tc.post(
                "/api/v1/auth/login",
                json={"username": uname, "password": DEMO_PASSWORD},
            )
            assert resp.status_code == 200, f"Failed login for {uname}: {resp.text}"
            tokens[uname] = {"Authorization": f"Bearer {resp.json()['access_token']}"}
    app.dependency_overrides.clear()
    return tokens
# PR 104: Add comprehensive backend API tests
