"""
Session Service
================
Business logic for learning session lifecycle management.

Handles:
- Session creation with agent initialization
- Session state management (active/paused/completed)
- Time tracking
- Agent state persistence (conversation history, active sub-agents)
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import structlog
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    Chapter,
    LearningSession,
    Message,
    SessionStatus,
    TodoItem,
)

logger = structlog.get_logger(__name__)


class SessionService:
    """Manages learning session lifecycle."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_session(
        self,
        user_id: uuid.UUID,
        mode: str,
        title: str,
        chapter_id: uuid.UUID | None = None,
    ) -> LearningSession:
        """
        Create a new learning session and initialize agent context.

        For Chapter mode:
        - Loads the chapter's abstract overview
        - Loads the todo list items
        - Builds initial system prompt with chapter context
        - Initializes the Supervisor Agent state machine

        For Learn mode:
        - Creates an open-ended exploration session
        - Initializes with a flexible system prompt
        """
        # Build initial agent state
        agent_state: dict = {
            "mode": mode,
            "active_agents": ["supervisor"],
            "conversation_summary": "",
            "current_topic": None,
            "concepts_covered": [],
        }

        system_prompt = ""

        if chapter_id:
            # Load chapter context
            result = await self.db.execute(
                select(Chapter).where(Chapter.id == chapter_id)
            )
            chapter = result.scalar_one_or_none()
            if chapter:
                agent_state["chapter_title"] = chapter.title
                agent_state["chapter_overview"] = chapter.abstract_overview or ""

                # Load todo items for structured learning
                todos_result = await self.db.execute(
                    select(TodoItem)
                    .where(TodoItem.chapter_id == chapter_id)
                    .order_by(TodoItem.order_index)
                )
                todos = todos_result.scalars().all()
                agent_state["todo_items"] = [
                    {
                        "index": t.order_index,
                        "title": t.title,
                        "description": t.description,
                        "completed": t.is_completed,
                    }
                    for t in todos
                ]

                # TODO: Build system prompt via DSPy engine
                system_prompt = (
                    f"You are The Inevitable's learning assistant. "
                    f"The student is studying: {chapter.title}. "
                    f"Guide them through the chapter's learning objectives "
                    f"following the structured to-do list."
                )
        else:
            system_prompt = (
                "You are The Inevitable's learning assistant in Learn mode. "
                "The student wants to explore topics freely. "
                "Help them learn effectively while tracking concepts covered."
            )

        session = LearningSession(
            user_id=user_id,
            mode=mode,
            chapter_id=chapter_id,
            title=title,
            system_prompt=system_prompt,
        )
        session.agent_state = agent_state
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)

        # Create initial system message
        if system_prompt:
            system_msg = Message(
                session_id=session.id,
                role="system",
                content=system_prompt,
            )
            self.db.add(system_msg)
            await self.db.flush()

        logger.info(
            "session_created",
            session_id=str(session.id),
            mode=mode,
            has_chapter=bool(chapter_id),
        )

        return session

    async def complete_session(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> LearningSession:
        """
        Mark a session as completed. Triggers:
        - Auto Note Builder Agent (generates session notes)
        - Progress record updates
        - Analytics event
        """
        result = await self.db.execute(
            select(LearningSession).where(
                LearningSession.id == session_id,
                LearningSession.user_id == user_id,
            )
        )
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError("Session not found")

        session.status = SessionStatus.COMPLETED

        # Calculate total time from message timestamps
        time_result = await self.db.execute(
            select(
                func.min(Message.created_at),
                func.max(Message.created_at),
            ).where(Message.session_id == session_id)
        )
        row = time_result.one_or_none()
        if row and row[0] and row[1]:
            delta = row[1] - row[0]
            session.total_time_seconds = int(delta.total_seconds())

        await self.db.flush()
        await self.db.refresh(session)

        # TODO: Trigger Auto Note Builder Agent
        # TODO: Update progress records for concepts covered

        logger.info(
            "session_completed",
            session_id=str(session_id),
            total_time_seconds=session.total_time_seconds,
        )

        return session

    async def get_conversation_context(
        self,
        session_id: uuid.UUID,
        max_messages: int = 50,
    ) -> list[dict[str, str]]:
        """
        Build the conversation context for agent invocation.
        Returns messages in OpenAI format: [{"role": ..., "content": ...}]
        """
        result = await self.db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at.asc())
            .limit(max_messages)
        )
        messages = result.scalars().all()
        return [
            {"role": m.role, "content": m.content}
            for m in messages
        ]
