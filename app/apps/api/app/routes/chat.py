"""
Chat Routes — THE CORE LEARNING INTERFACE
==========================================
This is the main interaction layer where users communicate with
The Inevitable's agent system. Messages flow through the Supervisor
Agent which delegates to specialized sub-agents.

Flow:
  User message → Supervisor Agent → Sub-agent delegation →
  Streaming response (SSE) → Client rendering

Streaming uses Server-Sent Events (SSE) via FastAPI's StreamingResponse.
Each chunk is typed: token | citation | agent_switch | complete | error
"""

from __future__ import annotations

import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import (
    AgentType,
    LearningSession,
    Message,
    SessionStatus,
    User,
)
from app.schemas.schemas import MessageCreate, MessageResponse, StreamChunk

router = APIRouter()


async def _stream_agent_response(
    session: LearningSession,
    user_message: str,
    db: AsyncSession,
) -> AsyncGenerator[str, None]:
    """
    Stream response from the Supervisor Agent via SSE.

    Flow:
    1. Invoke the Supervisor Agent with session state
    2. Stream tokens as they're generated
    3. Emit agent_switch events when delegation occurs
    4. Emit citations from RAG retrieval
    5. Save the complete response to the database
    6. Emit a 'complete' event with the final message
    """
    from app.agents.supervisor import SupervisorAgent
    from app.services.session_service import SessionService

    # --- Phase 1: Initialize Supervisor Agent ---
    supervisor = SupervisorAgent(
        session_id=session.id,
        user_id=session.user_id,
        db=db,
    )

    # Load conversation history
    session_service = SessionService(db)
    conversation_history = await session_service.get_conversation_context(
        session.id, max_messages=30
    )

    # --- Phase 2: Stream from Supervisor Agent ---
    full_response = ""
    active_agent = "supervisor"
    model_used = "gemini-2.5-flash"
    total_tokens = 0

    try:
        async for chunk in supervisor.astream(user_message, conversation_history):
            yield _sse_encode(chunk)

            if chunk.type == "token":
                full_response += chunk.content
                total_tokens += 1
            elif chunk.type == "agent_switch":
                active_agent = chunk.content
            elif chunk.type == "complete" and chunk.metadata:
                model_used = chunk.metadata.get("model", model_used)
    except Exception as exc:
        yield _sse_encode(
            StreamChunk(
                type="error",
                content=f"Agent processing error: {exc}",
            )
        )
        full_response = f"I apologize, but I encountered an error: {exc}"

    # --- Phase 3: Save assistant message ---
    if full_response:
        assistant_msg = Message(
            session_id=session.id,
            role="assistant",
            content=full_response,
            agent_type=active_agent,
            model_used=model_used,
            prompt_tokens=0,
            completion_tokens=total_tokens,
        )
        db.add(assistant_msg)
        await db.flush()
        await db.refresh(assistant_msg)

        # --- Phase 4: Complete event ---
        yield _sse_encode(
            StreamChunk(
                type="complete",
                content=str(assistant_msg.id),
                metadata={
                    "prompt_tokens": 0,
                    "completion_tokens": total_tokens,
                    "model": model_used,
                    "agent": active_agent,
                },
            )
        )


def _sse_encode(chunk: StreamChunk) -> str:
    """Encode a StreamChunk as an SSE data line."""
    return f"data: {chunk.model_dump_json()}\n\n"


@router.post(
    "/{session_id}/messages",
    status_code=status.HTTP_200_OK,
    summary="Send a message in a learning session (streaming)",
)
async def send_message(
    session_id: uuid.UUID,
    data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message to the learning session. The Supervisor Agent
    processes it and streams back a response via Server-Sent Events.

    The response stream emits typed chunks:
    - **token**: Individual response tokens for progressive rendering
    - **citation**: Source references from Agentic RAG retrieval
    - **agent_switch**: Notification when supervisor delegates to a sub-agent
    - **complete**: Final event with message ID and token usage
    - **error**: Error information if processing fails
    """
    # Validate session ownership and status
    result = await db.execute(
        select(LearningSession).where(
            LearningSession.id == session_id,
            LearningSession.user_id == current_user.id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status not in (SessionStatus.ACTIVE, SessionStatus.PAUSED):
        raise HTTPException(
            status_code=400,
            detail=f"Session is {session.status.value}, cannot send messages",
        )

    # Resume if paused
    if session.status == SessionStatus.PAUSED:
        session.status = SessionStatus.ACTIVE

    # Persist user message
    user_msg = Message(
        session_id=session.id,
        role="user",
        content=data.content,
    )
    db.add(user_msg)
    await db.flush()

    # Stream response via SSE
    return StreamingResponse(
        _stream_agent_response(session, data.content, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@router.get(
    "/{session_id}/messages",
    response_model=list[MessageResponse],
    summary="Get conversation history",
)
async def list_messages(
    session_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MessageResponse]:
    """Retrieve paginated message history for a session."""
    # Verify ownership
    session_result = await db.execute(
        select(LearningSession.id).where(
            LearningSession.id == session_id,
            LearningSession.user_id == current_user.id,
        )
    )
    if not session_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Session not found")

    result = await db.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    messages = result.scalars().all()
    return [MessageResponse.model_validate(m) for m in messages]


@router.post(
    "/{session_id}/messages/non-streaming",
    response_model=MessageResponse,
    summary="Send a message (non-streaming fallback)",
)
async def send_message_sync(
    session_id: uuid.UUID,
    data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Non-streaming message endpoint for clients that don't support SSE.
    Waits for the full response before returning.
    """
    result = await db.execute(
        select(LearningSession).where(
            LearningSession.id == session_id,
            LearningSession.user_id == current_user.id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status not in (SessionStatus.ACTIVE, SessionStatus.PAUSED):
        raise HTTPException(
            status_code=400,
            detail=f"Session is {session.status.value}, cannot send messages",
        )

    if session.status == SessionStatus.PAUSED:
        session.status = SessionStatus.ACTIVE

    # Persist user message
    user_msg = Message(
        session_id=session.id,
        role="user",
        content=data.content,
    )
    db.add(user_msg)
    await db.flush()

    # Invoke Supervisor Agent (non-streaming)
    from app.agents.supervisor import SupervisorAgent
    from app.services.session_service import SessionService

    supervisor = SupervisorAgent(
        session_id=session.id,
        user_id=current_user.id,
        db=db,
    )

    session_service = SessionService(db)
    conversation_history = await session_service.get_conversation_context(
        session.id, max_messages=30
    )

    response_text = await supervisor.run(data.content, conversation_history)

    assistant_msg = Message(
        session_id=session.id,
        role="assistant",
        content=response_text,
        agent_type="supervisor",
        model_used="gemini-2.5-flash",
    )
    db.add(assistant_msg)
    await db.flush()
    await db.refresh(assistant_msg)

    return MessageResponse.model_validate(assistant_msg)
