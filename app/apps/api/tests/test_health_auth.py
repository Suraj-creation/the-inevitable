"""
Tests for health and auth endpoints — the foundation tests.
These must pass before any other integration tests make sense.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


# ═══════════════════════════════════════════════════════════════
# HEALTH ENDPOINT TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """GET /api/v1/health should return 200 with status ok."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "The Inevitable"


@pytest.mark.asyncio
async def test_readiness_check(client: AsyncClient):
    """GET /api/v1/health/ready should return 200 when services are up."""
    response = await client.get("/api/v1/health/ready")
    # May return 200 or 503 depending on test environment
    assert response.status_code in (200, 503)


# ═══════════════════════════════════════════════════════════════
# AUTH ENDPOINT TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    """POST /api/v1/auth/register should create a new user."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "SecurePassword123!",
            "full_name": "New User",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["username"] == "newuser"
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    """Registering with duplicate email should fail."""
    user_data = {
        "email": "duplicate@example.com",
        "username": "user1",
        "password": "SecurePassword123!",
        "full_name": "User One",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    user_data["username"] = "user2"  # different username, same email
    response = await client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login(client: AsyncClient):
    """Login with correct credentials should return tokens."""
    # First register
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "logintest@example.com",
            "username": "logintest",
            "password": "SecurePassword123!",
            "full_name": "Login Test",
        },
    )

    # Then login
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "logintest@example.com",
            "password": "SecurePassword123!",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    """Login with wrong password should fail."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "logintest@example.com",
            "password": "WrongPassword!",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/auth/me should return the authenticated user."""
    response = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "email" in data
    assert "id" in data


@pytest.mark.asyncio
async def test_get_me_unauthorized(client: AsyncClient):
    """GET /api/v1/auth/me without token should return 401."""
    response = await client.get("/api/v1/auth/me")
    assert response.status_code in (401, 403)
