"""
Learning Sessions Routes
========================
Create and manage learning sessions — the core interaction model.
Each session runs in either Chapter mode (structured, persistent) or
Learn mode (flexible, exploratory). The Supervisor Agent orchestrates
the session lifecycle.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import Chapter, LearningMode, LearningSession, SessionStatus, User
from app.schemas.schemas import SessionCreate, SessionDetail, SessionResponse

router = APIRouter()


@router.post(
    "/",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new learning session",
)
async def create_session(
    data: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    """
    Start a new learning session. The Supervisor Agent initializes the pipeline:
    - Chapter mode: loads the chapter's abstract + todo list as system context
    - Learn mode: opens a flexible exploration session

    The Supervisor Agent then activates sub-agents based on the session context.
    """
    # Validate chapter if provided
    if data.chapter_id:
        result = await db.execute(
            select(Chapter).where(
                Chapter.id == data.chapter_id,
                Chapter.created_by == current_user.id,
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Chapter not found")

    session = LearningSession(
        user_id=current_user.id,
        mode=LearningMode(data.mode),
        chapter_id=data.chapter_id,
        title=data.title,
    )
    db.add(session)
    await db.flush()
    await db.refresh(session)

    # TODO: Initialize Supervisor Agent state for this session
    # - Build initial system prompt via DSP engine
    # - Load chapter context if chapter mode
    # - Activate relevant sub-agents

    return SessionResponse.model_validate(session)


@router.get(
    "/",
    response_model=list[SessionResponse],
    summary="List user's learning sessions",
)
async def list_sessions(
    status_filter: str | None = None,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SessionResponse]:
    """List all learning sessions for the current user."""
    query = select(LearningSession).where(
        LearningSession.user_id == current_user.id
    )
    if status_filter:
        query = query.where(LearningSession.status == SessionStatus(status_filter))

    query = query.order_by(LearningSession.updated_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    sessions = result.scalars().all()
    return [SessionResponse.model_validate(s) for s in sessions]


@router.get(
    "/{session_id}",
    response_model=SessionDetail,
    summary="Get session details with messages",
)
async def get_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionDetail:
    """Get a session with its full conversation history."""
    result = await db.execute(
        select(LearningSession).where(
            LearningSession.id == session_id,
            LearningSession.user_id == current_user.id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionDetail.model_validate(session)


@router.patch(
    "/{session_id}/pause",
    response_model=SessionResponse,
    summary="Pause a session",
)
async def pause_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    """Pause an active learning session. State is preserved for resumption."""
    result = await db.execute(
        select(LearningSession).where(
            LearningSession.id == session_id,
            LearningSession.user_id == current_user.id,
            LearningSession.status == SessionStatus.ACTIVE,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Active session not found")

    session.status = SessionStatus.PAUSED
    await db.flush()
    await db.refresh(session)
    return SessionResponse.model_validate(session)


@router.patch(
    "/{session_id}/resume",
    response_model=SessionResponse,
    summary="Resume a paused session",
)
async def resume_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    """Resume a paused session. Agents restore context from saved state."""
    result = await db.execute(
        select(LearningSession).where(
            LearningSession.id == session_id,
            LearningSession.user_id == current_user.id,
            LearningSession.status == SessionStatus.PAUSED,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Paused session not found")

    session.status = SessionStatus.ACTIVE
    await db.flush()
    await db.refresh(session)
    return SessionResponse.model_validate(session)
