"""
The Inevitable — Test Configuration
====================================

Pytest configuration, fixtures, and shared test utilities.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Environment, Settings, get_settings
from app.core.database import Base, get_db
from app.main import create_app


# ── Test Settings Override ───────────────────────────────────

def get_test_settings() -> Settings:
    """Override settings for testing."""
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        DEBUG=True,
        SECRET_KEY="test-secret-key-not-for-production",
        DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/inevitable_test",
        DATABASE_ECHO=False,
    )


# ── Database Fixtures ────────────────────────────────────────

TEST_ENGINE = create_async_engine(
    get_test_settings().DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

TEST_SESSION_FACTORY = async_sessionmaker(
    bind=TEST_ENGINE,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a clean database session for each test."""
    async with TEST_SESSION_FACTORY() as session:
        try:
            yield session
        finally:
            await session.rollback()


# ── App Fixtures ─────────────────────────────────────────────

@pytest_asyncio.fixture
async def app():
    """Create a test application instance."""
    test_app = create_app()

    # Override settings
    test_app.dependency_overrides[get_settings] = get_test_settings

    # Override DB session
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with TEST_SESSION_FACTORY() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    test_app.dependency_overrides[get_db] = override_get_db

    yield test_app


@pytest_asyncio.fixture
async def client(app) -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client for testing API endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Auth Helpers ─────────────────────────────────────────────

@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    """Register a test user and return auth headers."""
    user_data = {
        "email": f"test-{uuid.uuid4().hex[:8]}@example.com",
        "username": f"testuser_{uuid.uuid4().hex[:8]}",
        "password": "TestPassword123!",
        "full_name": "Test User",
    }

    # Register
    response = await client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 201, f"Registration failed: {response.text}"

    # Login
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": user_data["email"], "password": user_data["password"]},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"

    tokens = response.json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}
