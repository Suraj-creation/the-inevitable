"""
Agent-to-Agent (A2A) Communication Service
=============================================
Implements the inter-agent message bus as described in Vision.md §XXV and
Core-functionalities §XVII.

Architecture:
  - An AsyncMessageBus backed by an in-process queue (upgradeable to Redis Pub/Sub)
  - Agents post messages to named channels; other agents subscribe and react
  - All messages are persisted to the DB for audit + context retrieval

Message types:
  context_share   — supervisor → sub-agent (background context hand-off)
  feedback        — educator-agent → student-agent (cross-agent feedback)
  task_delegate   — supervisor → sub-agent (delegate a sub-task)
  query           — sub-agent → sub-agent (ask peer agent for domain help)
  result          — sub-agent → supervisor (return result to orchestrator)
  alert           — any → educator-agent (alert educator about student struggle)
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()

# ── In-Process Message Bus ─────────────────────────────────────────


class A2AMessage:
    """A message between two agents."""

    def __init__(
        self,
        *,
        from_agent: str,
        to_agent: str,
        message_type: str,
        payload: dict[str, Any],
        session_id: str | None = None,
        user_id: str | None = None,
    ) -> None:
        self.id = str(uuid.uuid4())
        self.from_agent = from_agent
        self.to_agent = to_agent
        self.message_type = message_type
        self.payload = payload
        self.session_id = session_id
        self.user_id = user_id
        self.timestamp = datetime.utcnow().isoformat()
        self.is_responded = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "message_type": self.message_type,
            "payload": self.payload,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "timestamp": self.timestamp,
        }


class A2AMessageBus:
    """
    Async in-process message bus for agent-to-agent communication.

    Usage:
        bus = A2AMessageBus()
        # Subscribe an agent
        await bus.subscribe("RevisionAgent", my_handler_coroutine)
        # Post a message
        await bus.post(A2AMessage(from_agent="Supervisor", to_agent="RevisionAgent", ...))
    """

    _instance: A2AMessageBus | None = None

    def __init__(self) -> None:
        self._subscribers: dict[str, list] = {}
        self._message_log: list[A2AMessage] = []
        self._queues: dict[str, asyncio.Queue] = {}

    @classmethod
    def get_instance(cls) -> "A2AMessageBus":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def subscribe(self, agent_name: str, handler) -> None:
        """Register a handler coroutine for messages addressed to agent_name."""
        if agent_name not in self._subscribers:
            self._subscribers[agent_name] = []
        self._subscribers[agent_name].append(handler)
        logger.debug("a2a.subscribed", agent=agent_name)

    async def post(self, message: A2AMessage) -> None:
        """Post a message to the bus — all subscribers of to_agent will receive it."""
        self._message_log.append(message)
        logger.info(
            "a2a.message_posted",
            from_agent=message.from_agent,
            to_agent=message.to_agent,
            type=message.message_type,
            msg_id=message.id,
        )

        handlers = self._subscribers.get(message.to_agent, [])
        if not handlers:
            logger.warning("a2a.no_subscribers", to_agent=message.to_agent)
            return

        tasks = [asyncio.create_task(h(message)) for h in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def post_and_wait(
        self,
        message: A2AMessage,
        timeout_seconds: float = 30.0,
    ) -> dict[str, Any] | None:
        """
        Post a message and wait for a response payload.

        The responder must call bus.reply(original_message_id, payload).
        Returns the response payload or None on timeout.
        """
        response_queue: asyncio.Queue = asyncio.Queue(maxsize=1)
        self._queues[message.id] = response_queue

        await self.post(message)

        try:
            result = await asyncio.wait_for(response_queue.get(), timeout=timeout_seconds)
            return result
        except asyncio.TimeoutError:
            logger.warning("a2a.timeout", msg_id=message.id, to_agent=message.to_agent)
            return None
        finally:
            self._queues.pop(message.id, None)

    async def reply(self, original_message_id: str, payload: dict[str, Any]) -> None:
        """Called by a handler to reply to a post_and_wait message."""
        queue = self._queues.get(original_message_id)
        if queue:
            await queue.put(payload)

    def get_history(
        self,
        *,
        session_id: str | None = None,
        user_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Return recent message history, optionally filtered by session/user."""
        messages = self._message_log
        if session_id:
            messages = [m for m in messages if m.session_id == session_id]
        if user_id:
            messages = [m for m in messages if m.user_id == user_id]
        return [m.to_dict() for m in messages[-limit:]]


# ── Agent Communication Helpers ────────────────────────────────────


async def share_context_with_agent(
    *,
    from_agent: str,
    to_agent: str,
    context: dict[str, Any],
    session_id: str | None = None,
    user_id: str | None = None,
) -> None:
    """Helper: share context from one agent to another."""
    bus = A2AMessageBus.get_instance()
    msg = A2AMessage(
        from_agent=from_agent,
        to_agent=to_agent,
        message_type="context_share",
        payload=context,
        session_id=session_id,
        user_id=user_id,
    )
    await bus.post(msg)


async def delegate_task(
    *,
    from_agent: str,
    to_agent: str,
    task: str,
    task_data: dict[str, Any],
    session_id: str | None = None,
    user_id: str | None = None,
    wait_for_result: bool = False,
    timeout: float = 30.0,
) -> dict[str, Any] | None:
    """
    Delegate a task from one agent to another.

    Returns the result dict if wait_for_result=True, else None.
    """
    bus = A2AMessageBus.get_instance()
    msg = A2AMessage(
        from_agent=from_agent,
        to_agent=to_agent,
        message_type="task_delegate",
        payload={"task": task, **task_data},
        session_id=session_id,
        user_id=user_id,
    )
    if wait_for_result:
        return await bus.post_and_wait(msg, timeout_seconds=timeout)
    await bus.post(msg)
    return None


async def alert_educator(
    *,
    from_agent: str,
    alert_type: str,
    message: str,
    student_id: str,
    session_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """
    Send an alert to the educator agent (for student struggle, confusion, etc.).
    Alert types: struggling, disengaged, mastered, needs_human_review
    """
    bus = A2AMessageBus.get_instance()
    msg = A2AMessage(
        from_agent=from_agent,
        to_agent="EducatorAgent",
        message_type="alert",
        payload={
            "alert_type": alert_type,
            "message": message,
            "student_id": student_id,
            "metadata": metadata or {},
        },
        session_id=session_id,
        user_id=student_id,
    )
    await bus.post(msg)


# ── Singleton Accessor ─────────────────────────────────────────────

def get_a2a_bus() -> A2AMessageBus:
    return A2AMessageBus.get_instance()
