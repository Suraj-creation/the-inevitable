"""
InsForge MCP Client
====================
Connects The Inevitable's agents to the InsForge managed backend via
its REST API and PostgREST data layer.

InsForge provides:
  - Managed PostgreSQL (read/write via PostgREST)
  - Admin Database API  (table creation, schema inspection)
  - Auth                (user management via /auth/*)
  - Storage             (file uploads / downloads)
  - Serverless Functions (via /functions/v1/*)
  - Realtime            (WebSocket pub/sub)

Connection details come from environment / Settings:
  INSFORGE_URL     = https://<project>.insforge.app
  INSFORGE_API_KEY = ik_<your_key>
"""

from __future__ import annotations

from typing import Any

import httpx
import structlog

from app.core.config import get_settings

logger = structlog.get_logger(__name__)


class InsForgeClient:
    """
    Thin async HTTP wrapper around the InsForge REST API.

    Usage:
        client = InsForgeClient()
        tables = await client.list_tables()
        rows   = await client.select("subjects")
        ok     = await client.insert("notes", {"title": "...", "content": "..."})
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.INSFORGE_URL.rstrip("/")
        self.api_key = settings.INSFORGE_API_KEY
        self._headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # ── Internal helper ────────────────────────────────────────

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            headers=self._headers,
            timeout=30.0,
        )

    # ── Admin — Table Management ────────────────────────────────

    async def list_tables(self) -> list[dict[str, Any]]:
        """List all user tables in the InsForge Postgres project."""
        async with self._client() as http:
            resp = await http.get("/api/database/tables")
            resp.raise_for_status()
            data = resp.json()
            logger.debug("insforge_list_tables", count=len(data))
            return data

    async def get_table_schema(self, table_name: str) -> dict[str, Any]:
        """Return column definitions for a table."""
        async with self._client() as http:
            resp = await http.get(f"/api/database/tables/{table_name}/schema")
            resp.raise_for_status()
            return resp.json()

    async def create_table(self, table_name: str, columns: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Create a new table.
        columns: [{"name": "id", "type": "uuid", "primaryKey": True}, ...]
        """
        payload = {"name": table_name, "columns": columns}
        async with self._client() as http:
            resp = await http.post("/api/database/tables", json=payload)
            resp.raise_for_status()
            logger.info("insforge_create_table", table=table_name)
            return resp.json()

    # ── Data — PostgREST layer ──────────────────────────────────

    async def select(
        self,
        table: str,
        filters: dict[str, str] | None = None,
        columns: str = "*",
        limit: int = 100,
        order: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        SELECT rows from a PostgREST-exposed table.

        filters: {"user_id": "eq.some-uuid", "is_active": "eq.true"}
        """
        params: dict[str, Any] = {"select": columns, "limit": limit}
        if filters:
            params.update(filters)
        if order:
            params["order"] = order

        async with self._client() as http:
            resp = await http.get(f"/{table}", params=params)
            resp.raise_for_status()
            return resp.json()

    async def insert(
        self,
        table: str,
        record: dict[str, Any],
        return_representation: bool = True,
    ) -> dict[str, Any]:
        """INSERT a row and return the created record."""
        headers = {}
        if return_representation:
            headers["Prefer"] = "return=representation"

        async with self._client() as http:
            resp = await http.post(f"/{table}", json=record, headers=headers)
            resp.raise_for_status()
            result = resp.json()
            return result[0] if isinstance(result, list) else result

    async def update(
        self,
        table: str,
        filters: dict[str, str],
        updates: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """UPDATE rows matching filters."""
        params = {**filters}
        headers = {"Prefer": "return=representation"}
        async with self._client() as http:
            resp = await http.patch(f"/{table}", json=updates, params=params, headers=headers)
            resp.raise_for_status()
            return resp.json()

    async def delete(
        self,
        table: str,
        filters: dict[str, str],
    ) -> bool:
        """DELETE rows matching filters."""
        async with self._client() as http:
            resp = await http.delete(f"/{table}", params=filters)
            resp.raise_for_status()
            return True

    # ── Storage ────────────────────────────────────────────────

    async def upload_file(
        self,
        bucket: str,
        path: str,
        content: bytes,
        content_type: str = "application/octet-stream",
    ) -> dict[str, Any]:
        """Upload a file to InsForge Storage."""
        async with self._client() as http:
            resp = await http.post(
                f"/storage/v1/object/{bucket}/{path}",
                content=content,
                headers={"Content-Type": content_type},
            )
            resp.raise_for_status()
            logger.info("insforge_upload", bucket=bucket, path=path)
            return resp.json()

    async def get_file_url(self, bucket: str, path: str) -> str:
        """Return a public URL for a stored file."""
        return f"{self.base_url}/storage/v1/object/public/{bucket}/{path}"

    # ── Auth ───────────────────────────────────────────────────

    async def get_users(self, page: int = 1, per_page: int = 50) -> list[dict[str, Any]]:
        """List auth users (requires service role key)."""
        async with self._client() as http:
            resp = await http.get("/auth/v1/admin/users", params={"page": page, "per_page": per_page})
            resp.raise_for_status()
            return resp.json().get("users", [])

    # ── Serverless Functions ───────────────────────────────────

    async def invoke_function(
        self,
        function_name: str,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        """Invoke an InsForge serverless (Deno) function."""
        async with self._client() as http:
            resp = await http.post(
                f"/functions/v1/{function_name}",
                json=payload or {},
            )
            resp.raise_for_status()
            logger.info("insforge_invoke_function", fn=function_name)
            return resp.json()

    # ── Health / Connection check ─────────────────────────────

    async def health_check(self) -> bool:
        """Verify that InsForge is reachable and the key is valid."""
        try:
            await self.list_tables()
            return True
        except Exception as exc:
            logger.warning("insforge_health_check_failed", error=str(exc))
            return False


# ── Module-level singleton ────────────────────────────────────

_insforge_client: InsForgeClient | None = None


def get_insforge_client() -> InsForgeClient:
    """Return the shared InsForgeClient singleton."""
    global _insforge_client
    if _insforge_client is None:
        _insforge_client = InsForgeClient()
    return _insforge_client
