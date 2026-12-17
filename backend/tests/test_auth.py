"""
Tests for authentication endpoints.
"""

import pytest


class TestRegister:
    def test_register_success(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "new@ekis.dev",
            "full_name": "New User",
            "password": "SecurePass123",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "new@ekis.dev"
        assert data["full_name"] == "New User"
        assert "hashed_password" not in data  # never expose hash

    def test_register_duplicate_email(self, client, registered_user):
        resp = client.post("/api/v1/auth/register", json={
            "email": "test@ekis.dev",  # already registered
            "full_name": "Duplicate",
            "password": "AnotherPass123",
        })
        assert resp.status_code == 400
        assert "already exists" in resp.json()["detail"].lower()

    def test_register_invalid_email(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "not-an-email",
            "full_name": "Test",
            "password": "TestPass123",
        })
        assert resp.status_code == 422

    def test_register_short_password(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "valid@ekis.dev",
            "full_name": "Test",
            "password": "short",  # < 8 chars
        })
        assert resp.status_code == 422

    def test_register_invalid_role(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "valid@ekis.dev",
            "full_name": "Test",
            "password": "TestPass123",
            "role": "superuser",  # not allowed
        })
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, registered_user):
        resp = client.post("/api/v1/auth/login", data={
            "username": "test@ekis.dev",
            "password": "TestPass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 20

    def test_login_wrong_password(self, client, registered_user):
        resp = client.post("/api/v1/auth/login", data={
            "username": "test@ekis.dev",
            "password": "WrongPassword",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/v1/auth/login", data={
            "username": "nobody@ekis.dev",
            "password": "TestPass123",
        })
        assert resp.status_code == 401

    def test_get_me(self, client, auth_headers, registered_user):
        resp = client.get("/api/v1/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "test@ekis.dev"
        assert data["role"] == "admin"

    def test_get_me_no_token(self, client):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    def test_get_me_invalid_token(self, client):
        resp = client.get("/api/v1/auth/me",
                          headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401
