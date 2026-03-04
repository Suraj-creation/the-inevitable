"""
Tests for Sessions & Chat endpoints.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


# ═══════════════════════════════════════════════════════════════
# SESSION TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_create_session(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/sessions should create a learning session."""
    response = await client.post(
        "/api/v1/sessions",
        json={"mode": "learn", "title": "Test Session"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["mode"] == "learn"
    assert data["title"] == "Test Session"
    assert "id" in data


@pytest.mark.asyncio
async def test_create_session_chapter_mode(client: AsyncClient, auth_headers: dict):
    """Session with chapter mode should load chapter context."""
    # Create subject + chapter
    subj = await client.post(
        "/api/v1/subjects", json={"name": "Math"}, headers=auth_headers
    )
    ch = await client.post(
        "/api/v1/chapters",
        json={
            "title": "Algebra",
            "description": "Linear equations",
            "subject_id": subj.json()["id"],
        },
        headers=auth_headers,
    )

    response = await client.post(
        "/api/v1/sessions",
        json={
            "mode": "chapter",
            "title": "Algebra Session",
            "chapter_id": ch.json()["id"],
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["chapter_id"] == ch.json()["id"]


@pytest.mark.asyncio
async def test_list_sessions(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/sessions should list user's sessions."""
    # Create a session
    await client.post(
        "/api/v1/sessions",
        json={"mode": "learn", "title": "List Test"},
        headers=auth_headers,
    )

    response = await client.get("/api/v1/sessions", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_session(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/sessions/{id} should return session details."""
    create = await client.post(
        "/api/v1/sessions",
        json={"mode": "learn", "title": "Get Test"},
        headers=auth_headers,
    )
    session_id = create.json()["id"]

    response = await client.get(
        f"/api/v1/sessions/{session_id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["id"] == session_id


@pytest.mark.asyncio
async def test_delete_session(client: AsyncClient, auth_headers: dict):
    """DELETE /api/v1/sessions/{id} should remove the session."""
    create = await client.post(
        "/api/v1/sessions",
        json={"mode": "learn", "title": "Delete Test"},
        headers=auth_headers,
    )
    session_id = create.json()["id"]

    response = await client.delete(
        f"/api/v1/sessions/{session_id}", headers=auth_headers
    )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_create_session_unauthorized(client: AsyncClient):
    """Creating session without auth should fail."""
    response = await client.post(
        "/api/v1/sessions",
        json={"mode": "learn", "title": "No Auth"},
    )
    assert response.status_code in (401, 403)


# ═══════════════════════════════════════════════════════════════
# CHAT TESTS (light — actual agent streaming tested separately)
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_chat_requires_session(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/chat should require a valid session_id."""
    response = await client.post(
        "/api/v1/chat",
        json={
            "session_id": "00000000-0000-0000-0000-000000000000",
            "message": "Hello",
        },
        headers=auth_headers,
    )
    # Should fail because session doesn't exist
    assert response.status_code in (404, 400, 422)
