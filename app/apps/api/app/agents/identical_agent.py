"""
Identical Agent — The Digital Twin
=====================================
Every user on The Inevitable has an Identical Agent: a personal AI
twin that knows them better than they know themselves.

Responsibilities:
  - Builds a rich personal context model from every interaction
  - Remembers the student's strengths, weaknesses, quirks, goals
  - Provides the Supervisor with deep student-specific context
  - Powers hyper-personalised responses across all sessions
  - Acts as the foundation for the Advanced Life Agent (Phase 2)

Architecture:
  - Backed by MemoryService (mem0) for persistent cross-session memory
  - Reads User model preferences from DB
  - Exposes get_context() for injection into any system prompt
  - update_context() is called after every session
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.memory_service import get_memory_service

logger = structlog.get_logger(__name__)

# How many recent memories to include in context
MAX_CONTEXT_MEMORIES = 20


class IdenticalAgent:
    """
    Personal digital twin for a specific user.

    Usage:
        agent = IdenticalAgent(user_id=user_id, db=db)
        context = await agent.get_context(query="photosynthesis")
        await agent.update_context(session_messages, chapter_title)
    """

    def __init__(self, user_id: uuid.UUID, db: AsyncSession):
        self.user_id = user_id
        self.db = db
        self.memory_svc = get_memory_service()
        self._user_cache: dict[str, Any] | None = None

    async def _load_user(self) -> dict[str, Any]:
        """Load user preferences and profile from DB."""
        if self._user_cache is not None:
            return self._user_cache
        try:
            from app.models.models import User
            result = await self.db.execute(
                select(User).where(User.id == self.user_id)
            )
            user = result.scalar_one_or_none()
            if user:
                self._user_cache = {
                    "grade": user.grade,
                    "learning_style": user.learning_style,
                    "full_name": user.full_name,
                    "preferences": user.preferences or {},
                }
            else:
                self._user_cache = {}
        except Exception as exc:
            logger.warning("identical_agent_load_user_failed", error=str(exc))
            self._user_cache = {}
        return self._user_cache

    async def get_context(
        self,
        query: str | None = None,
        include_preferences: bool = True,
    ) -> str:
        """
        Return a rich context string about this student.
        Injected into any agent's system prompt.

        Args:
            query: If provided, search memories semantically
            include_preferences: Include DB-stored preferences
        """
        user = await self._load_user()
        sections: list[str] = []

        # User profile
        if include_preferences and user:
            profile_lines = []
            if user.get("full_name"):
                profile_lines.append(f"Name: {user['full_name']}")
            if user.get("grade"):
                profile_lines.append(f"Grade: Class {user['grade']} (CBSE)")
            if user.get("learning_style"):
                profile_lines.append(f"Learning style: {user['learning_style']}")
            prefs = user.get("preferences", {})
            if prefs.get("pedagogy_style"):
                profile_lines.append(f"Pedagogy preference: {prefs['pedagogy_style']}")
            if prefs.get("density"):
                profile_lines.append(f"Content density preference: {prefs['density']}")
            if profile_lines:
                sections.append("**Student Profile**\n" + "\n".join(f"  - {l}" for l in profile_lines))

        # Long-term memories
        memory_context = await self.memory_svc.get_context_string(
            user_id=str(self.user_id),
            query=query,
            max_memories=MAX_CONTEXT_MEMORIES,
        )
        if memory_context:
            sections.append(f"**Long-Term Memory**\n{memory_context}")

        if not sections:
            return ""

        return "\n\n".join(sections)

    async def update_context(
        self,
        messages: list[dict[str, str]],
        chapter_title: str | None = None,
        session_id: str | None = None,
    ) -> None:
        """
        Extract and store new memories from a completed session.
        Called at the end of every learning session.

        Stores:
        - Key facts the student demonstrated understanding of
        - Topics they struggled with
        - Questions they asked (shows curiosity or confusion)
        - Their conversational patterns
        """
        if not messages:
            return

        # Augment messages with metadata before storing
        enriched = list(messages)
        if chapter_title:
            enriched.insert(0, {
                "role": "system",
                "content": f"This conversation was about: {chapter_title}",
            })

        await self.memory_svc.add_from_conversation(
            messages=enriched,
            user_id=str(self.user_id),
            session_id=session_id,
        )
        logger.info(
            "identical_agent_context_updated",
            user_id=str(self.user_id),
            msg_count=len(messages),
        )

    async def record_fact(
        self,
        fact: str,
        category: str = "learning",
    ) -> None:
        """
        Store a specific fact about the student.
        E.g.: "Student always gets confused about electronegativity direction."
        """
        await self.memory_svc.add(
            content=fact,
            user_id=str(self.user_id),
            metadata={"category": category},
        )

    async def get_persona_description(self) -> str:
        """
        Return a short paragraph describing the student based on memories.
        Used in the Supervisor system prompt for hyper-personalisation.
        """
        all_memories = await self.memory_svc.get_all(str(self.user_id))
        if not all_memories:
            return ""

        # Summarise first 10 memories into a persona
        from app.services.llm_service import get_llm_service
        llm = get_llm_service()

        memory_text = "\n".join(
            f"- {m.get('memory') or m.get('content') or str(m)}"
            for m in all_memories[:10]
        )

        try:
            response = await llm.complete(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You create concise student personas from memory notes. "
                            "Write 2-3 sentences describing the student's learning style, "
                            "strengths, and areas for growth."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Student memories:\n{memory_text}",
                    },
                ],
                task_type="fast",
                temperature=0.4,
                max_tokens=256,
            )
            return response.content
        except Exception:
            return ""


# ── Factory ────────────────────────────────────────────────────────

def get_identical_agent(user_id: uuid.UUID, db: AsyncSession) -> IdenticalAgent:
    """Return an IdenticalAgent instance for the given user."""
    return IdenticalAgent(user_id=user_id, db=db)
