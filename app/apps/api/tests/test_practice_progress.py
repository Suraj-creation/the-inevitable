"""
Tests for Practice Mode & Progress endpoints.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


# ═══════════════════════════════════════════════════════════════
# PRACTICE TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_create_practice_set(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/practice should create a practice set."""
    response = await client.post(
        "/api/v1/practice",
        json={
            "subject": "Mathematics",
            "difficulty": 3,
            "count": 3,
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["total_problems"] >= 1
    assert data["score"] == 0.0


@pytest.mark.asyncio
async def test_list_practice_sets(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/practice should list practice sets."""
    # Create one first
    await client.post(
        "/api/v1/practice",
        json={"subject": "Science", "difficulty": 2, "count": 2},
        headers=auth_headers,
    )

    response = await client.get("/api/v1/practice", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_get_practice_set(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/practice/{id} should return the practice set."""
    create = await client.post(
        "/api/v1/practice",
        json={"subject": "English", "difficulty": 1, "count": 2},
        headers=auth_headers,
    )
    set_id = create.json()["id"]

    response = await client.get(
        f"/api/v1/practice/{set_id}", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == set_id
    assert "problems" in data


@pytest.mark.asyncio
async def test_submit_answer(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/practice/{id}/submit should evaluate an answer."""
    create = await client.post(
        "/api/v1/practice",
        json={"subject": "Math", "difficulty": 1, "count": 2},
        headers=auth_headers,
    )
    set_id = create.json()["id"]

    # Get the practice set to find the correct answer
    ps = await client.get(
        f"/api/v1/practice/{set_id}", headers=auth_headers
    )
    problems = ps.json().get("problems", [])
    if problems:
        correct_answer = problems[0].get("correct_answer", "A")

        response = await client.post(
            f"/api/v1/practice/{set_id}/submit",
            json={"problem_index": 0, "answer": correct_answer},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "is_correct" in data
        assert "correct_answer" in data
        assert "explanation" in data
        assert data["is_correct"] is True


@pytest.mark.asyncio
async def test_submit_invalid_index(client: AsyncClient, auth_headers: dict):
    """Submitting answer for invalid problem index should fail."""
    create = await client.post(
        "/api/v1/practice",
        json={"subject": "Test", "difficulty": 1, "count": 1},
        headers=auth_headers,
    )
    set_id = create.json()["id"]

    response = await client.post(
        f"/api/v1/practice/{set_id}/submit",
        json={"problem_index": 999, "answer": "A"},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_practice_unauthorized(client: AsyncClient):
    """Practice endpoints require authentication."""
    response = await client.get("/api/v1/practice")
    assert response.status_code in (401, 403)


# ═══════════════════════════════════════════════════════════════
# PROGRESS TESTS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_get_progress_summary(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/progress/summary should return progress overview."""
    response = await client.get(
        "/api/v1/progress/summary", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    # Should have some structure even if empty
    assert isinstance(data, dict)


@pytest.mark.asyncio
async def test_list_progress_records(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/progress should return progress records."""
    response = await client.get("/api/v1/progress", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_due_for_review(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/progress/due-for-review should return due concepts."""
    response = await client.get(
        "/api/v1/progress/due-for-review", headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)
