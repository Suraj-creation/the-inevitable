"""
Subjects Routes
===============
CRUD for academic subjects. Supports CBSE Class 1-12 and custom subjects.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import Subject, User
from app.schemas.schemas import SubjectResponse

router = APIRouter()


@router.get(
    "/",
    response_model=list[SubjectResponse],
    summary="List all subjects",
)
async def list_subjects(
    grade: int | None = None,
    is_cbse: bool | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[SubjectResponse]:
    """
    List all available subjects. Optionally filter by grade level or CBSE flag.
    Agents use this to build context for learner sessions.
    """
    query = select(Subject)
    if grade is not None:
        query = query.where(Subject.grade_level == grade)
    if is_cbse is not None:
        query = query.where(Subject.is_cbse == is_cbse)

    result = await db.execute(query.order_by(Subject.name))
    subjects = result.scalars().all()
    return [SubjectResponse.model_validate(s) for s in subjects]


@router.get(
    "/{subject_id}",
    response_model=SubjectResponse,
    summary="Get a subject by ID",
)
async def get_subject(
    subject_id: str,
    db: AsyncSession = Depends(get_db),
) -> SubjectResponse:
    """Get a single subject by ID."""
    import uuid

    result = await db.execute(
        select(Subject).where(Subject.id == uuid.UUID(subject_id))
    )
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    return SubjectResponse.model_validate(subject)
