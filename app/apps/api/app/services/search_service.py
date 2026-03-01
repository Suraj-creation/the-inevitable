"""
Search Service (Meilisearch-compatible full-text search)
=========================================================
Vision: "Universal Knowledge Scraping & Inference Engine — full-text
search across all documents, notes, sessions"
Core-functionalities §XXXIX

Provides both:
  1. Meilisearch client (fast full-text search when Meilisearch is running)
  2. PostgreSQL full-text search fallback (always available)

The service transparently falls back between the two, so the API route
works in any environment.
"""

from __future__ import annotations

from typing import Any

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings

logger = structlog.get_logger()

# ── Meilisearch client (optional) ─────────────────────────────────

_meilisearch_client = None


def _get_meilisearch():
    """Lazily initialise Meilisearch client if host is configured."""
    global _meilisearch_client
    if _meilisearch_client is not None:
        return _meilisearch_client

    settings = get_settings()
    host = getattr(settings, "MEILISEARCH_HOST", None)
    if not host:
        return None

    try:
        import meilisearch  # optional dependency

        key = getattr(settings, "MEILISEARCH_KEY", "")
        _meilisearch_client = meilisearch.Client(host, key)
        logger.info("search.meilisearch_connected", host=host)
        return _meilisearch_client
    except ImportError:
        logger.info("search.meilisearch_not_installed")
        return None
    except Exception as exc:
        logger.warning("search.meilisearch_init_failed", error=str(exc))
        return None


# ── Indexing ───────────────────────────────────────────────────────

async def index_note(*, note_id: str, user_id: str, title: str, content: str, tags: list[str]) -> None:
    """Index a note for full-text search."""
    ms = _get_meilisearch()
    if ms:
        try:
            ms.index("notes").add_documents([{
                "id": note_id, "user_id": user_id, "title": title,
                "content": content[:2000], "tags": tags, "type": "note",
            }])
        except Exception as exc:
            logger.debug("search.index_note_failed", error=str(exc)[:80])


async def index_chapter(*, chapter_id: str, title: str, subject: str, grade: int, overview: str) -> None:
    """Index a chapter for search."""
    ms = _get_meilisearch()
    if ms:
        try:
            ms.index("chapters").add_documents([{
                "id": chapter_id, "title": title, "subject": subject,
                "grade": grade, "overview": overview[:1000], "type": "chapter",
            }])
        except Exception as exc:
            logger.debug("search.index_chapter_failed", error=str(exc)[:80])


# ── Search ─────────────────────────────────────────────────────────

async def search(
    *,
    db: AsyncSession,
    user_id: str,
    query: str,
    scope: str = "all",  # all | notes | chapters | sessions
    limit: int = 20,
) -> dict[str, Any]:
    """
    Full-text search across the platform.
    Uses Meilisearch when available, falls back to PostgreSQL FTS.
    """
    ms = _get_meilisearch()

    if ms:
        return await _meilisearch_search(ms=ms, user_id=user_id, query=query, scope=scope, limit=limit)

    return await _postgres_search(db=db, user_id=user_id, query=query, scope=scope, limit=limit)


async def _meilisearch_search(
    *, ms, user_id: str, query: str, scope: str, limit: int,
) -> dict[str, Any]:
    """Full-text search via Meilisearch."""
    results = {"notes": [], "chapters": [], "sessions": []}
    try:
        if scope in ("all", "notes"):
            hits = ms.index("notes").search(query, {
                "filter": f"user_id = {user_id}",
                "limit": limit,
                "attributesToHighlight": ["title", "content"],
            })
            results["notes"] = hits.get("hits", [])

        if scope in ("all", "chapters"):
            hits = ms.index("chapters").search(query, {"limit": limit})
            results["chapters"] = hits.get("hits", [])

    except Exception as exc:
        logger.warning("search.meilisearch_query_failed", error=str(exc))

    return {"query": query, "scope": scope, "source": "meilisearch", **results}


async def _postgres_search(
    *, db: AsyncSession, user_id: str, query: str, scope: str, limit: int,
) -> dict[str, Any]:
    """Full-text search fallback using PostgreSQL tsvector."""
    results: dict[str, Any] = {"notes": [], "chapters": [], "sessions": []}

    try:
        if scope in ("all", "notes"):
            note_rows = await db.execute(
                text("""
                    SELECT id, title, content, tags, created_at
                    FROM notes
                    WHERE user_id = :uid
                      AND to_tsvector('english', coalesce(title,'') || ' ' || coalesce(content,''))
                          @@ plainto_tsquery('english', :q)
                    ORDER BY created_at DESC
                    LIMIT :lim
                """),
                {"uid": user_id, "q": query, "lim": limit},
            )
            results["notes"] = [
                {"id": str(r[0]), "title": r[1], "snippet": (r[2] or "")[:300], "tags": r[3], "type": "note"}
                for r in note_rows.fetchall()
            ]
    except Exception as exc:
        logger.debug("search.pg_notes_failed", error=str(exc)[:80])

    try:
        if scope in ("all", "chapters"):
            ch_rows = await db.execute(
                text("""
                    SELECT c.id, c.title, c.abstract_overview, s.name as subject
                    FROM chapters c
                    JOIN subjects s ON s.id = c.subject_id
                    WHERE to_tsvector('english', coalesce(c.title,'') || ' ' || coalesce(c.abstract_overview,''))
                          @@ plainto_tsquery('english', :q)
                    LIMIT :lim
                """),
                {"q": query, "lim": limit},
            )
            results["chapters"] = [
                {"id": str(r[0]), "title": r[1], "snippet": (r[2] or "")[:200], "subject": r[3], "type": "chapter"}
                for r in ch_rows.fetchall()
            ]
    except Exception as exc:
        logger.debug("search.pg_chapters_failed", error=str(exc)[:80])

    total = sum(len(v) for v in results.values() if isinstance(v, list))
    return {"query": query, "scope": scope, "source": "postgres_fts", "total": total, **results}
