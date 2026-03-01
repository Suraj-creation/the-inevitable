"""
InsForge MCP Tools
==================
Agent-callable tool functions that use the InsForgeClient.
These are registered in TOOL_REGISTRY and can be called by any agent
(Supervisor, WorldToday, AutoNote, Practice, etc.) via the agentic
tool protocol.

Every function here is:
  - Async
  - Self-documenting (docstring = tool description for LLM)
  - Returning a plain dict or list (JSON-serialisable)
"""

from __future__ import annotations

from typing import Any

import structlog

from app.mcp.insforge_client import get_insforge_client

logger = structlog.get_logger(__name__)


# ── Database (PostgREST) Tools ────────────────────────────────

async def insforge_list_tables() -> list[str]:
    """List all tables in the InsForge database."""
    client = get_insforge_client()
    tables = await client.list_tables()
    return [t.get("name", t) if isinstance(t, dict) else str(t) for t in tables]


async def insforge_select(
    table: str,
    filters: dict[str, str] | None = None,
    columns: str = "*",
    limit: int = 50,
) -> list[dict[str, Any]]:
    """
    Query rows from an InsForge table via PostgREST.
    filters: PostgREST filter expressions, e.g. {"user_id": "eq.some-uuid"}
    """
    client = get_insforge_client()
    return await client.select(table=table, filters=filters, columns=columns, limit=limit)


async def insforge_insert(
    table: str,
    record: dict[str, Any],
) -> dict[str, Any]:
    """Insert a record into an InsForge table and return the created row."""
    client = get_insforge_client()
    result = await client.insert(table=table, record=record)
    logger.info("insforge_insert", table=table)
    return result


async def insforge_update(
    table: str,
    filters: dict[str, str],
    updates: dict[str, Any],
) -> list[dict[str, Any]]:
    """Update rows matching filters in an InsForge table."""
    client = get_insforge_client()
    return await client.update(table=table, filters=filters, updates=updates)


async def insforge_delete(
    table: str,
    filters: dict[str, str],
) -> dict[str, Any]:
    """Delete rows matching filters from an InsForge table."""
    client = get_insforge_client()
    ok = await client.delete(table=table, filters=filters)
    return {"success": ok}


# ── Schema Tools ──────────────────────────────────────────────

async def insforge_get_schema(table: str) -> dict[str, Any]:
    """Return the column schema definition for an InsForge table."""
    client = get_insforge_client()
    return await client.get_table_schema(table)


# ── Storage Tools ─────────────────────────────────────────────

async def insforge_get_file_url(bucket: str, path: str) -> str:
    """Return a public URL for an InsForge Storage file."""
    client = get_insforge_client()
    return await client.get_file_url(bucket=bucket, path=path)


# ── Function Invocation ───────────────────────────────────────

async def insforge_invoke_function(
    function_name: str,
    payload: dict[str, Any] | None = None,
) -> Any:
    """
    Invoke an InsForge serverless Deno function by name.
    payload: optional JSON body sent to the function.
    """
    client = get_insforge_client()
    return await client.invoke_function(function_name=function_name, payload=payload)


# ── Health ────────────────────────────────────────────────────

async def insforge_health() -> dict[str, Any]:
    """Check InsForge connectivity. Returns {connected: bool}."""
    client = get_insforge_client()
    connected = await client.health_check()
    return {"connected": connected}


# ── Tool Registry Entries ─────────────────────────────────────

INSFORGE_TOOL_REGISTRY: dict[str, dict[str, Any]] = {
    "insforge_list_tables": {
        "function": insforge_list_tables,
        "description": "List all tables in the InsForge database",
        "parameters": {},
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_select": {
        "function": insforge_select,
        "description": "Query rows from an InsForge table",
        "parameters": {
            "table": "string",
            "filters": "dict (optional)",
            "columns": "string (optional, default '*')",
            "limit": "integer (optional, default 50)",
        },
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_insert": {
        "function": insforge_insert,
        "description": "Insert a record into an InsForge table",
        "parameters": {
            "table": "string",
            "record": "dict",
        },
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_update": {
        "function": insforge_update,
        "description": "Update rows matching filters in an InsForge table",
        "parameters": {
            "table": "string",
            "filters": "dict (PostgREST filter expressions)",
            "updates": "dict",
        },
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_delete": {
        "function": insforge_delete,
        "description": "Delete rows matching filters from an InsForge table",
        "parameters": {
            "table": "string",
            "filters": "dict (PostgREST filter expressions)",
        },
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_get_schema": {
        "function": insforge_get_schema,
        "description": "Return column schema for an InsForge table",
        "parameters": {"table": "string"},
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_get_file_url": {
        "function": insforge_get_file_url,
        "description": "Get a public URL for a file in InsForge Storage",
        "parameters": {"bucket": "string", "path": "string"},
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_invoke_function": {
        "function": insforge_invoke_function,
        "description": "Invoke an InsForge serverless function",
        "parameters": {
            "function_name": "string",
            "payload": "dict (optional)",
        },
        "requires_db": False,
        "category": "insforge",
    },
    "insforge_health": {
        "function": insforge_health,
        "description": "Check InsForge backend connectivity",
        "parameters": {},
        "requires_db": False,
        "category": "insforge",
    },
}
