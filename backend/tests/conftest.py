"""
Pytest configuration and shared fixtures.

Uses an in-memory SQLite database for tests so MySQL is not required.
Each test gets a fresh database — no state leaks between tests.
"""

import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Make the app importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), "..", ".."))

from app.db.database import Base, get_db
from app.main import app

# In-memory SQLite — fast, no MySQL needed
SQLITE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLITE_URL,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Replace the real DB session with the test SQLite session."""
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function", autouse=True)
def setup_database():
    """Create all tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def registered_user(client):
    """Register and return a test user."""
    resp = client.post("/api/v1/auth/register", json={
        "email": "test@ekis.dev",
        "full_name": "Test User",
        "password": "TestPass123",
        "role": "admin",
    })
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
def auth_headers(client, registered_user):
    """Login and return auth headers."""
    resp = client.post("/api/v1/auth/login", data={
        "username": "test@ekis.dev",
        "password": "TestPass123",
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def workspace(client, auth_headers):
    """Create and return a test workspace."""
    resp = client.post("/api/v1/workspaces",
        json={"name": "Test Workspace", "description": "For testing"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()
