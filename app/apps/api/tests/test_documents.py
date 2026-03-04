"""
Tests for Document upload & RAG query endpoints.
"""

from __future__ import annotations

import io

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_upload_document(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/documents/upload should accept a file."""
    file_content = b"This is a test document with some learning content."
    response = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("test.txt", io.BytesIO(file_content), "text/plain")},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "test.txt"
    assert data["file_size_bytes"] == len(file_content)
    assert data["is_processed"] is False


@pytest.mark.asyncio
async def test_upload_unsupported_type(client: AsyncClient, auth_headers: dict):
    """Uploading unsupported file type should fail."""
    response = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("test.exe", io.BytesIO(b"binary"), "application/x-msdownload")},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_documents(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/documents should list uploaded documents."""
    response = await client.get("/api/v1/documents", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_get_document(client: AsyncClient, auth_headers: dict):
    """GET /api/v1/documents/{id} should return document details."""
    # Upload first
    upload = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("get_test.txt", io.BytesIO(b"content"), "text/plain")},
        headers=auth_headers,
    )
    doc_id = upload.json()["id"]

    response = await client.get(
        f"/api/v1/documents/{doc_id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["id"] == doc_id


@pytest.mark.asyncio
async def test_delete_document(client: AsyncClient, auth_headers: dict):
    """DELETE /api/v1/documents/{id} should remove the document."""
    upload = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("delete_me.txt", io.BytesIO(b"bye"), "text/plain")},
        headers=auth_headers,
    )
    doc_id = upload.json()["id"]

    response = await client.delete(
        f"/api/v1/documents/{doc_id}", headers=auth_headers
    )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_document_not_found(client: AsyncClient, auth_headers: dict):
    """Accessing non-existent document should return 404."""
    response = await client.get(
        "/api/v1/documents/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_rag_query(client: AsyncClient, auth_headers: dict):
    """POST /api/v1/documents/query should execute RAG query."""
    response = await client.post(
        "/api/v1/documents/query",
        json={
            "query": "What is photosynthesis?",
            "max_results": 3,
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "strategy_used" in data


@pytest.mark.asyncio
async def test_documents_unauthorized(client: AsyncClient):
    """Document endpoints require authentication."""
    response = await client.get("/api/v1/documents")
    assert response.status_code in (401, 403)
