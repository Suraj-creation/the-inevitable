"""
Tests for Subjects & Chapters CRUD endpoints.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


# ═══════════════════════════════════════════════════════════════
# SUBJECT TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_create_subject(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/subjects should create a new subject."""
    response = await client.post(
        "/api/v1/subjects",
        json={"name": "Mathematics", "description": "Class 10 Mathematics"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Mathematics"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_subjects(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/subjects should return user's subjects."""
    # Create a subject first
    await client.post(
        "/api/v1/subjects",
        json={"name": "Physics"},
        headers=auth_headers,
    )

    response = await client.get("/api/v1/subjects", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_list_subjects_unauthorized(client: AsyncClient):
    """GET /api/v1/subjects without auth should fail."""
    response = await client.get("/api/v1/subjects")
    assert response.status_code in (401, 403)


# ═══════════════════════════════════════════════════════════════
# CHAPTER TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_create_chapter(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/chapters should create a chapter under a subject."""
    # Create subject first
    subj_resp = await client.post(
        "/api/v1/subjects",
        json={"name": "Biology"},
        headers=auth_headers,
    )
    subject_id = subj_resp.json()["id"]

    response = await client.post(
        "/api/v1/chapters",
        json={
            "title": "Photosynthesis",
            "description": "Light and dark reactions",
            "subject_id": subject_id,
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Photosynthesis"
    assert data["subject_id"] == subject_id


@pytest.mark.asyncio
async def test_list_chapters(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/chapters should return user's chapters."""
    response = await client.get("/api/v1/chapters", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_create_chapter_invalid_subject(client: AsyncClient, auth_headers: dict):
    """Creating a chapter with non-existent subject should fail."""
    response = await client.post(
        "/api/v1/chapters",
        json={
            "title": "Test Chapter",
            "description": "Test",
            "subject_id": "00000000-0000-0000-0000-000000000000",
        },
        headers=auth_headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_chapter_detail(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/chapters/{id} should return chapter with todos."""
    # Create subject + chapter
    subj = await client.post(
        "/api/v1/subjects", json={"name": "Chemistry"}, headers=auth_headers
    )
    ch = await client.post(
        "/api/v1/chapters",
        json={
            "title": "Atomic Structure",
            "description": "Bohr model",
            "subject_id": subj.json()["id"],
        },
        headers=auth_headers,
    )
    chapter_id = ch.json()["id"]

    response = await client.get(
        f"/api/v1/chapters/{chapter_id}", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == chapter_id
    assert data["title"] == "Atomic Structure"


@pytest.mark.asyncio
async def test_delete_chapter(client: AsyncClient, auth_headers: dict):
    """DELETE /api/v1/chapters/{id} should remove the chapter."""
    subj = await client.post(
        "/api/v1/subjects", json={"name": "History"}, headers=auth_headers
    )
    ch = await client.post(
        "/api/v1/chapters",
        json={
            "title": "French Revolution",
            "description": "1789",
            "subject_id": subj.json()["id"],
        },
        headers=auth_headers,
    )
    chapter_id = ch.json()["id"]

    response = await client.delete(
        f"/api/v1/chapters/{chapter_id}", headers=auth_headers
    )
    assert response.status_code == 204

    # Verify it's gone
    get_resp = await client.get(
        f"/api/v1/chapters/{chapter_id}", headers=auth_headers
    )
    assert get_resp.status_code == 404
