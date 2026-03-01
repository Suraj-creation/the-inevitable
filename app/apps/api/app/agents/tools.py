"""
Agent Tools — MCP-compatible tool definitions
===============================================
These tools are available to agents via the Model Context Protocol (MCP).
Each tool is a callable that agents can invoke to interact with external
systems (database, RAG, search, etc.).

Tool Categories:
- Database tools: CRUD operations on models
- RAG tools: Document retrieval
- Search tools: Web search, Meilisearch
- Progress tools: Mastery tracking
- Utility tools: Math evaluation, code execution
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    Chapter,
    Document,
    Note,
    NoteType,
    ProgressRecord,
    Subject,
    TodoItem,
)

logger = structlog.get_logger(__name__)


# ─── Database Tools ──────────────────────────────────────────────

async def tool_get_chapter_todos(
    chapter_id: str,
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """Get all to-do items for a chapter, ordered by index."""
    result = await db.execute(
        select(TodoItem)
        .where(TodoItem.chapter_id == uuid.UUID(chapter_id))
        .order_by(TodoItem.order_index)
    )
    todos = result.scalars().all()
    return [
        {
            "index": t.order_index,
            "title": t.title,
            "description": t.description or "",
            "completed": t.is_completed,
            "mastery": t.mastery_level.value if t.mastery_level else "not_started",
        }
        for t in todos
    ]


async def tool_mark_todo_complete(
    todo_id: str,
    db: AsyncSession,
) -> dict[str, Any]:
    """Mark a to-do item as completed."""
    result = await db.execute(
        select(TodoItem).where(TodoItem.id == uuid.UUID(todo_id))
    )
    todo = result.scalar_one_or_none()
    if not todo:
        return {"success": False, "error": "Todo not found"}

    todo.is_completed = True
    await db.flush()
    return {"success": True, "title": todo.title}


async def tool_create_note(
    user_id: str,
    title: str,
    content: str,
    subject: str = "",
    note_type: str = "detailed",
    session_id: str | None = None,
    tags: list[str] | None = None,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """Create a learning note (used by Auto Note Builder Agent)."""
    if db is None:
        return {"success": False, "error": "Database session required"}

    note = Note(
        user_id=uuid.UUID(user_id),
        title=title,
        content=content,
        note_type=NoteType(note_type),
        session_id=uuid.UUID(session_id) if session_id else None,
        subject=subject,
    )
    note.tags = tags or []
    db.add(note)
    await db.flush()
    await db.refresh(note)
    return {"success": True, "note_id": str(note.id), "title": title}


async def tool_get_subjects(
    grade: int | None = None,
    db: AsyncSession | None = None,
) -> list[dict[str, Any]]:
    """List available subjects, optionally filtered by grade."""
    if db is None:
        return []
    query = select(Subject)
    if grade:
        query = query.where(Subject.grade_level == grade)
    result = await db.execute(query)
    subjects = result.scalars().all()
    return [
        {"id": str(s.id), "name": s.name, "grade": s.grade_level}
        for s in subjects
    ]


# ─── RAG Tools ───────────────────────────────────────────────────

async def tool_rag_query(
    query: str,
    user_id: str,
    document_ids: list[str] | None = None,
    strategy: str = "auto",
    max_results: int = 5,
) -> list[dict[str, Any]]:
    """
    Query the Agentic RAG pipeline.

    The agent uses this tool to retrieve relevant content from
    the user's uploaded documents.
    """
    from app.services.rag_service import get_rag_orchestrator

    orchestrator = get_rag_orchestrator()
    result = await orchestrator.query(
        query=query,
        user_id=uuid.UUID(user_id),
        document_ids=[uuid.UUID(d) for d in document_ids] if document_ids else None,
        max_results=max_results,
    )
    return [
        {
            "content": r.content,
            "source": r.source,
            "page": r.page_number,
            "section": r.section,
            "confidence": r.confidence,
            "method": r.retrieval_method,
        }
        for r in result.results
    ]


# ─── Progress Tools ──────────────────────────────────────────────

async def tool_get_mastery(
    user_id: str,
    subject: str,
    concept: str,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """Get the user's mastery level for a specific concept."""
    if db is None:
        return {"error": "Database session required"}

    result = await db.execute(
        select(ProgressRecord).where(
            ProgressRecord.user_id == uuid.UUID(user_id),
            ProgressRecord.subject == subject,
            ProgressRecord.concept == concept,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        return {
            "mastery": "not_started",
            "confidence": 0.0,
            "practice_count": 0,
        }
    return {
        "mastery": record.mastery_level.value,
        "confidence": record.confidence_score,
        "practice_count": record.practice_count,
        "next_review": str(record.next_review_at) if record.next_review_at else None,
    }


async def tool_update_mastery(
    user_id: str,
    subject: str,
    concept: str,
    is_correct: bool,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    """Update mastery after a practice attempt (triggers SM-2 algorithm)."""
    if db is None:
        return {"error": "Database session required"}

    from app.services.progress_service import ProgressService

    service = ProgressService(db)
    record = await service.update_from_practice(
        user_id=uuid.UUID(user_id),
        subject=subject,
        concept=concept,
        is_correct=is_correct,
    )
    return {
        "mastery": record.mastery_level.value,
        "confidence": round(record.confidence_score, 3),
        "next_review": str(record.next_review_at) if record.next_review_at else None,
    }


# ─── Web / Search Tools ─────────────────────────────────────────

async def tool_web_search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """
    Search the web for current information.
    Used by the World-Today Agent for real-time context.
    """
    # TODO: Integrate with search API (SearXNG / Brave Search)
    logger.info("web_search", query=query[:100])
    return [
        {
            "title": f"[Web Search] Result for: {query}",
            "snippet": "Web search integration pending (SearXNG).",
            "url": "",
        }
    ]


# ─── Tool Registry ──────────────────────────────────────────────

TOOL_REGISTRY: dict[str, dict[str, Any]] = {
    "get_chapter_todos": {
        "function": tool_get_chapter_todos,
        "description": "Get all to-do items for a chapter",
        "parameters": {"chapter_id": "string"},
        "requires_db": True,
    },
    "mark_todo_complete": {
        "function": tool_mark_todo_complete,
        "description": "Mark a to-do item as completed",
        "parameters": {"todo_id": "string"},
        "requires_db": True,
    },
    "create_note": {
        "function": tool_create_note,
        "description": "Create a learning note",
        "parameters": {
            "user_id": "string",
            "title": "string",
            "content": "string",
            "subject": "string (optional)",
            "note_type": "string (optional)",
        },
        "requires_db": True,
    },
    "rag_query": {
        "function": tool_rag_query,
        "description": "Query documents via Agentic RAG",
        "parameters": {
            "query": "string",
            "user_id": "string",
            "document_ids": "list[string] (optional)",
            "strategy": "string (optional)",
        },
        "requires_db": False,
    },
    "get_mastery": {
        "function": tool_get_mastery,
        "description": "Get mastery level for a concept",
        "parameters": {
            "user_id": "string",
            "subject": "string",
            "concept": "string",
        },
        "requires_db": True,
    },
    "update_mastery": {
        "function": tool_update_mastery,
        "description": "Update mastery after practice",
        "parameters": {
            "user_id": "string",
            "subject": "string",
            "concept": "string",
            "is_correct": "boolean",
        },
        "requires_db": True,
    },
    "web_search": {
        "function": tool_web_search,
        "description": "Search the web for information",
        "parameters": {"query": "string"},
        "requires_db": False,
    },
    "get_subjects": {
        "function": tool_get_subjects,
        "description": "List available subjects",
        "parameters": {"grade": "integer (optional)"},
        "requires_db": True,
    },
}

# ── Merge InsForge MCP tools into the unified registry ──────────────────────
# InsForge tools do NOT require the local AsyncSession — they call InsForge
# REST/PostgREST directly. They are auto-discovered here at module import.
try:
    from app.mcp.insforge_tools import INSFORGE_TOOL_REGISTRY  # noqa: PLC0415
    TOOL_REGISTRY.update(INSFORGE_TOOL_REGISTRY)
    logger.info("insforge_tools_registered", count=len(INSFORGE_TOOL_REGISTRY))
except Exception as _e:  # pragma: no cover — only fails if InsForge pkg missing
    logger.warning("insforge_tools_unavailable", error=str(_e))
