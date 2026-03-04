"""
Tests for Notes CRUD endpoints.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_note(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/notes should create a manual note."""
    response = await client.post(
        "/api/v1/notes",
        json={
            "title": "Test Note",
            "content": "This is test content.",
            "note_type": "detailed",
            "subject": "Physics",
            "tags": ["test", "physics"],
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Note"
    assert data["content"] == "This is test content."
    assert data["note_type"] == "detailed"


@pytest.mark.asyncio
async def test_list_notes(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/notes should list user's notes."""
    # Create a note
    await client.post(
        "/api/v1/notes",
        json={
            "title": "List Note",
            "content": "Content",
            "note_type": "short",
        },
        headers=auth_headers,
    )

    response = await client.get("/api/v1/notes", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_list_notes_filter_subject(client: AsyncClient, auth_headers: dict):
    """Filter notes by subject."""
    await client.post(
        "/api/v1/notes",
        json={
            "title": "Chemistry Note",
            "content": "Organic chemistry",
            "note_type": "detailed",
            "subject": "chemistry",
        },
        headers=auth_headers,
    )

    response = await client.get(
        "/api/v1/notes?subject=chemistry", headers=auth_headers
    )
    assert response.status_code == 200
    notes = response.json()
    for note in notes:
        assert note["subject"] == "chemistry"


@pytest.mark.asyncio
async def test_get_note(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/notes/{id} should return a specific note."""
    create = await client.post(
        "/api/v1/notes",
        json={"title": "Get Note", "content": "Detail", "note_type": "detailed"},
        headers=auth_headers,
    )
    note_id = create.json()["id"]

    response = await client.get(
        f"/api/v1/notes/{note_id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["id"] == note_id


@pytest.mark.asyncio
async def test_update_note_creates_version(client: AsyncClient, auth_headers: dict):
    """PUT /api/v1/notes/{id} should create a new version."""
    create = await client.post(
        "/api/v1/notes",
        json={"title": "V1 Note", "content": "Version 1", "note_type": "detailed"},
        headers=auth_headers,
    )
    note_id = create.json()["id"]

    response = await client.put(
        f"/api/v1/notes/{note_id}",
        json={
            "title": "V2 Note",
            "content": "Version 2 content",
            "note_type": "detailed",
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "V2 Note"
    assert data["version"] == 2


@pytest.mark.asyncio
async def test_delete_note(client: AsyncClient, auth_headers: dict):
    """DELETE /api/v1/notes/{id} should remove the note."""
    create = await client.post(
        "/api/v1/notes",
        json={"title": "Delete Me", "content": "Bye", "note_type": "short"},
        headers=auth_headers,
    )
    note_id = create.json()["id"]

    response = await client.delete(
        f"/api/v1/notes/{note_id}", headers=auth_headers
    )
    assert response.status_code == 204

    # Verify deleted
    get_resp = await client.get(
        f"/api/v1/notes/{note_id}", headers=auth_headers
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_note_not_found(client: AsyncClient, auth_headers: dict):
    """Accessing non-existent note should return 404."""
    response = await client.get(
        "/api/v1/notes/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_notes_unauthorized(client: AsyncClient):
    """Notes endpoints require authentication."""
    response = await client.get("/api/v1/notes")
    assert response.status_code in (401, 403)
