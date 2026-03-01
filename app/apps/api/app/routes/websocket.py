"""
WebSocket Route — Realtime Features
=====================================

Provides WebSocket endpoints for:
- Live chat streaming (alternative to SSE)
- Session state sync across devices
- Realtime progress updates
- Collaborative features (future)
- InsForge Realtime bridge

Architecture Law #3: Everything Is Interceptable.
All WebSocket messages pass through the agent middleware.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import structlog
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user_ws
from app.models.models import User

logger = structlog.get_logger(__name__)
router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections per user."""

    def __init__(self):
        # user_id -> list of active WebSocket connections
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        if user_id not in self._connections:
            self._connections[user_id] = []
        self._connections[user_id].append(websocket)
        logger.info("ws_connected", user_id=user_id, total=len(self._connections[user_id]))

    def disconnect(self, websocket: WebSocket, user_id: str):
        """Remove a WebSocket connection."""
        if user_id in self._connections:
            self._connections[user_id] = [
                ws for ws in self._connections[user_id] if ws != websocket
            ]
            if not self._connections[user_id]:
                del self._connections[user_id]
        logger.info("ws_disconnected", user_id=user_id)

    async def send_to_user(self, user_id: str, message: dict[str, Any]):
        """Send a message to all connections for a user."""
        connections = self._connections.get(user_id, [])
        dead: list[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        # Clean up dead connections
        for ws in dead:
            self._connections[user_id] = [
                c for c in self._connections.get(user_id, []) if c != ws
            ]

    async def broadcast(self, message: dict[str, Any]):
        """Broadcast a message to all connected users."""
        for user_id in list(self._connections.keys()):
            await self.send_to_user(user_id, message)

    @property
    def active_count(self) -> int:
        return sum(len(conns) for conns in self._connections.values())


# Global connection manager
manager = ConnectionManager()


@router.websocket("/connect")
async def websocket_endpoint(websocket: WebSocket):
    """
    Main WebSocket endpoint for realtime features.

    Protocol:
    1. Client connects with token as query param: ws://host/api/v1/ws/connect?token=xxx
    2. Server authenticates and accepts
    3. Bidirectional JSON messages:

    Client → Server messages:
      {"type": "subscribe", "channel": "session:uuid"}
      {"type": "unsubscribe", "channel": "session:uuid"}
      {"type": "chat", "session_id": "uuid", "content": "message"}
      {"type": "ping"}

    Server → Client messages:
      {"type": "connected", "user_id": "uuid"}
      {"type": "token", "content": "...", "session_id": "..."}
      {"type": "agent_switch", "agent": "...", "session_id": "..."}
      {"type": "progress_update", "data": {...}}
      {"type": "session_update", "session_id": "...", "data": {...}}
      {"type": "error", "message": "..."}
      {"type": "pong"}
    """
    # Authenticate via token query parameter
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    try:
        user = await get_current_user_ws(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    user_id = str(user.id)
    await manager.connect(websocket, user_id)

    # Send connection confirmation
    await websocket.send_json({
        "type": "connected",
        "user_id": user_id,
        "username": user.username,
    })

    subscriptions: set[str] = set()

    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = message.get("type", "")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})

            elif msg_type == "subscribe":
                channel = message.get("channel", "")
                if channel:
                    subscriptions.add(channel)
                    await websocket.send_json({
                        "type": "subscribed",
                        "channel": channel,
                    })
                    logger.info("ws_subscribe", user_id=user_id, channel=channel)

            elif msg_type == "unsubscribe":
                channel = message.get("channel", "")
                subscriptions.discard(channel)
                await websocket.send_json({
                    "type": "unsubscribed",
                    "channel": channel,
                })

            elif msg_type == "chat":
                # Handle chat message via agent pipeline
                session_id = message.get("session_id")
                content = message.get("content", "")

                if not session_id or not content:
                    await websocket.send_json({
                        "type": "error",
                        "message": "session_id and content required",
                    })
                    continue

                # Process through the agent pipeline
                await _handle_ws_chat(websocket, user, session_id, content)

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {msg_type}",
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as exc:
        logger.error("ws_error", user_id=user_id, error=str(exc))
        manager.disconnect(websocket, user_id)


async def _handle_ws_chat(
    websocket: WebSocket,
    user: User,
    session_id: str,
    content: str,
):
    """Process a chat message through the agent pipeline and stream via WebSocket."""
    from app.agents.supervisor import SupervisorAgent
    from app.services.session_service import SessionService
    from app.services.llm_service import get_llm_service
    from app.core.database import async_session_factory
    from app.models.models import Message as MessageModel

    try:
        # Send thinking indicator
        await websocket.send_json({
            "type": "thinking",
            "session_id": session_id,
        })

        async with async_session_factory() as db:
            # Get conversation history
            session_service = SessionService(db)
            try:
                history = await session_service.get_conversation_context(
                    uuid.UUID(session_id), max_messages=20
                )
            except Exception:
                history = []

            # Run supervisor agent
            supervisor = SupervisorAgent(llm_service=get_llm_service())
            result = await supervisor.run(
                user_message=content,
                conversation_history=history,
                user_id=str(user.id),
                session_id=session_id,
            )

            response_content = result.get("response", "I couldn't process that request.")
            agent_type = result.get("agent_used", "supervisor")

            # Send agent switch notification
            await websocket.send_json({
                "type": "agent_switch",
                "agent": agent_type,
                "session_id": session_id,
            })

            # Stream the response in chunks
            chunk_size = 20
            for i in range(0, len(response_content), chunk_size):
                chunk = response_content[i : i + chunk_size]
                await websocket.send_json({
                    "type": "token",
                    "content": chunk,
                    "session_id": session_id,
                })

            # Send completion
            await websocket.send_json({
                "type": "complete",
                "session_id": session_id,
                "agent": agent_type,
                "full_content": response_content,
            })

            # Save messages to DB
            try:
                user_msg = MessageModel(
                    session_id=uuid.UUID(session_id),
                    role="user",
                    content=content,
                )
                db.add(user_msg)

                assistant_msg = MessageModel(
                    session_id=uuid.UUID(session_id),
                    role="assistant",
                    content=response_content,
                    agent_type=agent_type,
                )
                db.add(assistant_msg)
                await db.commit()
            except Exception as exc:
                logger.warning("ws_save_error", error=str(exc))

    except Exception as exc:
        logger.error("ws_chat_error", error=str(exc))
        await websocket.send_json({
            "type": "error",
            "message": f"Agent processing error: {str(exc)}",
            "session_id": session_id,
        })


def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager for use in other modules."""
    return manager
