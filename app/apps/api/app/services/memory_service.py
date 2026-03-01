"""
Memory Service (mem0 Integration)
====================================
Wraps mem0ai to provide long-term, cross-session memory for every user.
The Identical Agent uses these memories to build a personal context model.

mem0 stores structured memories (facts, preferences, goals) extracted
from conversations.  Each memory has:
  - content   : the extracted fact
  - user_id   : the owner
  - metadata  : source session, timestamp, category

Usage:
    svc = get_memory_service()
    await svc.add("User struggles with integration by parts", user_id)
    memories = await svc.search("calculus", user_id)
    context = await svc.get_context_string(user_id)
"""

from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class MemoryService:
    """
    Async wrapper around mem0ai for long-term user memory.

    Falls back to a simple in-process dict when mem0 is not configured,
    so the system works without the dependency being installed.
    """

    def __init__(self) -> None:
        self._mem0: Any = None
        self._fallback: dict[str, list[dict[str, Any]]] = {}
        self._ready = False

    async def _ensure_init(self) -> None:
        if self._ready:
            return
        try:
            from mem0 import AsyncMemory  # type: ignore[import]
            from app.core.config import get_settings

            settings = get_settings()

            config: dict[str, Any] = {
                "vector_store": {
                    "provider": "qdrant",
                    "config": {
                        "host": settings.QDRANT_HOST,
                        "port": settings.QDRANT_PORT,
                        "collection_name": "inevitable_memories",
                    },
                },
                "llm": {
                    "provider": "litellm",
                    "config": {
                        "model": "gemini/gemini-2.5-flash",
                        "api_key": settings.GEMINI_API_KEY,
                    },
                },
                "embedder": {
                    "provider": "gemini",
                    "config": {
                        "model": "models/text-embedding-004",
                        "api_key": settings.GEMINI_API_KEY,
                    },
                },
            }
            self._mem0 = await AsyncMemory.from_config(config)
            self._ready = True
            logger.info("memory_service_init", backend="mem0")
        except Exception as exc:
            logger.warning("memory_service_fallback", reason=str(exc))
            self._ready = True  # Use fallback
            self._mem0 = None

    # ── Public API ─────────────────────────────────────────────

    async def add(
        self,
        content: str,
        user_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Store a new memory for the user."""
        await self._ensure_init()
        if self._mem0:
            try:
                await self._mem0.add(
                    content,
                    user_id=user_id,
                    metadata=metadata or {},
                )
                logger.debug("memory_added", user_id=user_id, preview=content[:60])
            except Exception as exc:
                logger.warning("memory_add_failed", error=str(exc))
        else:
            # Fallback: simple list
            if user_id not in self._fallback:
                self._fallback[user_id] = []
            self._fallback[user_id].append(
                {"content": content, "metadata": metadata or {}}
            )

    async def add_from_conversation(
        self,
        messages: list[dict[str, str]],
        user_id: str,
        session_id: str | None = None,
    ) -> None:
        """Extract and store memories from a conversation history."""
        await self._ensure_init()
        if self._mem0:
            try:
                await self._mem0.add(
                    messages,
                    user_id=user_id,
                    metadata={"session_id": session_id or ""},
                )
                logger.info(
                    "memory_extracted_from_conversation",
                    user_id=user_id,
                    msg_count=len(messages),
                )
            except Exception as exc:
                logger.warning("memory_conversation_failed", error=str(exc))

    async def search(
        self,
        query: str,
        user_id: str,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Semantic search over a user's memories."""
        await self._ensure_init()
        if self._mem0:
            try:
                results = await self._mem0.search(
                    query, user_id=user_id, limit=limit
                )
                return results.get("results", results) if isinstance(results, dict) else results
            except Exception as exc:
                logger.warning("memory_search_failed", error=str(exc))
                return []
        else:
            # Simple substring fallback
            user_mems = self._fallback.get(user_id, [])
            query_lower = query.lower()
            return [
                m for m in user_mems
                if query_lower in m["content"].lower()
            ][:limit]

    async def get_all(self, user_id: str) -> list[dict[str, Any]]:
        """Get all memories for a user."""
        await self._ensure_init()
        if self._mem0:
            try:
                results = await self._mem0.get_all(user_id=user_id)
                return results.get("results", results) if isinstance(results, dict) else results
            except Exception as exc:
                logger.warning("memory_get_all_failed", error=str(exc))
                return []
        else:
            return self._fallback.get(user_id, [])

    async def get_context_string(
        self,
        user_id: str,
        query: str | None = None,
        max_memories: int = 15,
    ) -> str:
        """
        Return a formatted string of the user's most relevant memories.
        Suitable for injecting directly into a system prompt.
        """
        if query:
            memories = await self.search(query, user_id, limit=max_memories)
        else:
            memories = await self.get_all(user_id)
            memories = memories[:max_memories]

        if not memories:
            return ""

        lines: list[str] = []
        for m in memories:
            if isinstance(m, dict):
                text = m.get("memory") or m.get("content") or str(m)
            else:
                text = str(m)
            lines.append(f"- {text}")

        return "Remembered about this student:\n" + "\n".join(lines)

    async def delete_user(self, user_id: str) -> None:
        """Delete all memories for a user (GDPR compliance)."""
        await self._ensure_init()
        if self._mem0:
            try:
                await self._mem0.delete_all(user_id=user_id)
            except Exception as exc:
                logger.warning("memory_delete_failed", error=str(exc))
        else:
            self._fallback.pop(user_id, None)


# ── Singleton ──────────────────────────────────────────────────────

_memory_service: MemoryService | None = None


def get_memory_service() -> MemoryService:
    """Return the shared MemoryService singleton."""
    global _memory_service
    if _memory_service is None:
        _memory_service = MemoryService()
    return _memory_service
