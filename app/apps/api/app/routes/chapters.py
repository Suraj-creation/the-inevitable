"""
Chapters Routes
===============
Create and manage learning chapters within subjects.
Each chapter is a persistent learning space where the To-Do List Agent
generates an abstract overview and hierarchical concept sequence.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import Chapter, Subject, TodoItem, User
from app.schemas.schemas import ChapterCreate, ChapterDetail, ChapterResponse

router = APIRouter()


@router.post(
    "/",
    response_model=ChapterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new chapter",
)
async def create_chapter(
    data: ChapterCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChapterResponse:
    """
    Create a new chapter within a subject. This triggers the To-Do List Agent
    to generate an abstract overview and hierarchical learning roadmap.
    """
    # Verify subject exists
    result = await db.execute(select(Subject).where(Subject.id == data.subject_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Subject not found")

    chapter = Chapter(
        title=data.title,
        description=data.description,
        subject_id=data.subject_id,
        created_by=current_user.id,
    )
    db.add(chapter)
    await db.flush()
    await db.refresh(chapter)

    # Trigger To-Do List Agent to generate abstract + todo items (fire-and-forget)
    try:
        import asyncio
        from app.agents.sub_agents import TodoListAgent

        async def _generate_roadmap():
            try:
                agent = TodoListAgent(db=db, user_id=current_user.id)
                await agent.run({
                    "chapter_id": str(chapter.id),
                    "chapter_title": data.title,
                    "message": data.title,
                    "grade": getattr(current_user, "grade", 10),
                })
            except Exception as exc:
                import logging
                logging.getLogger(__name__).warning(
                    f"TodoListAgent background task failed: {exc}"
                )

        asyncio.create_task(_generate_roadmap())
    except Exception:
        pass  # Non-critical — chapter still created

    return ChapterResponse.model_validate(chapter)


@router.get(
    "/",
    response_model=list[ChapterResponse],
    summary="List user's chapters",
)
async def list_chapters(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChapterResponse]:
    """List all chapters created by the current user, optionally filtered by subject."""
    query = select(Chapter).where(Chapter.created_by == current_user.id)
    if subject_id:
        query = query.where(Chapter.subject_id == subject_id)

    result = await db.execute(query.order_by(Chapter.created_at.desc()))
    chapters = result.scalars().all()
    return [ChapterResponse.model_validate(c) for c in chapters]


@router.get(
    "/{chapter_id}",
    response_model=ChapterDetail,
    summary="Get chapter with todo items",
)
async def get_chapter(
    chapter_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChapterDetail:
    """Get a chapter with its full hierarchical To-Do list."""
    result = await db.execute(
        select(Chapter)
        .where(Chapter.id == chapter_id, Chapter.created_by == current_user.id)
        .options(selectinload(Chapter.todo_items))
    )
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return ChapterDetail.model_validate(chapter)
