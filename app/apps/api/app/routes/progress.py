"""
Progress Routes
================
Track learning progress, mastery levels, and revision scheduling.

The SM-2 spaced-repetition algorithm drives revision scheduling:
- Each concept has a mastery level, confidence score, and review schedule
- Performance on practice problems updates the scheduling
- The Revision Agent uses this data to recommend what to review

Analytics endpoints provide dashboards with:
- Subject-level mastery breakdowns
- Daily/weekly learning streaks
- Time-on-task tracking
- Concept mastery heatmaps
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import (
    LearningSession,
    MasteryLevel,
    ProgressRecord,
    User,
)
from app.schemas.schemas import ProgressResponse, ProgressSummary

router = APIRouter()


@router.get(
    "/",
    response_model=list[ProgressResponse],
    summary="List progress records",
)
async def list_progress(
    subject: str | None = None,
    mastery_level: str | None = None,
    due_for_review: bool = False,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProgressResponse]:
    """
    List progress records for the current user.

    Filters:
    - `subject`: Filter by subject name
    - `mastery_level`: Filter by mastery level
    - `due_for_review`: Only show concepts due for review (next_review_at <= now)
    """
    query = select(ProgressRecord).where(
        ProgressRecord.user_id == current_user.id
    )

    if subject:
        query = query.where(ProgressRecord.subject == subject)
    if mastery_level:
        query = query.where(ProgressRecord.mastery_level == mastery_level)
    if due_for_review:
        query = query.where(
            ProgressRecord.next_review_at <= datetime.now(timezone.utc)
        )

    query = query.order_by(
        ProgressRecord.next_review_at.asc().nullsfirst()
    ).offset(offset).limit(limit)

    result = await db.execute(query)
    records = result.scalars().all()
    return [ProgressResponse.model_validate(r) for r in records]


@router.get(
    "/summary",
    response_model=ProgressSummary,
    summary="Get learning progress summary",
)
async def get_progress_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProgressSummary:
    """
    Get an aggregated summary of the user's learning progress.

    Returns:
    - Total concepts studied
    - Mastery level distribution
    - Overall mastery percentage
    - Concepts due for review
    - Total study time
    - Subject-level breakdowns
    """
    # Count concepts by mastery level
    mastery_counts = await db.execute(
        select(
            ProgressRecord.mastery_level,
            func.count(ProgressRecord.id),
        )
        .where(ProgressRecord.user_id == current_user.id)
        .group_by(ProgressRecord.mastery_level)
    )
    mastery_dist = {
        str(level): count for level, count in mastery_counts.all()
    }

    # Total concepts
    total_result = await db.execute(
        select(func.count(ProgressRecord.id)).where(
            ProgressRecord.user_id == current_user.id
        )
    )
    total_concepts = total_result.scalar() or 0

    # Concepts due for review
    due_result = await db.execute(
        select(func.count(ProgressRecord.id)).where(
            ProgressRecord.user_id == current_user.id,
            ProgressRecord.next_review_at <= datetime.now(timezone.utc),
        )
    )
    concepts_due = due_result.scalar() or 0

    # Average confidence score
    avg_result = await db.execute(
        select(func.avg(ProgressRecord.confidence_score)).where(
            ProgressRecord.user_id == current_user.id
        )
    )
    avg_confidence = avg_result.scalar() or 0.0

    # Total study time from sessions
    time_result = await db.execute(
        select(func.sum(LearningSession.total_time_seconds)).where(
            LearningSession.user_id == current_user.id
        )
    )
    total_study_seconds = time_result.scalar() or 0

    # Subject breakdown
    subject_stats = await db.execute(
        select(
            ProgressRecord.subject,
            func.count(ProgressRecord.id).label("concept_count"),
            func.avg(ProgressRecord.confidence_score).label("avg_confidence"),
        )
        .where(ProgressRecord.user_id == current_user.id)
        .group_by(ProgressRecord.subject)
    )
    subjects = {
        row.subject: {
            "concept_count": row.concept_count,
            "avg_confidence": round(float(row.avg_confidence or 0), 2),
        }
        for row in subject_stats.all()
    }

    # Calculate overall mastery percentage
    mastered_count = mastery_dist.get(MasteryLevel.MASTERED.value, 0)
    proficient_count = mastery_dist.get(MasteryLevel.PROFICIENT.value, 0)
    overall_mastery = 0.0
    if total_concepts > 0:
        overall_mastery = round(
            ((mastered_count * 1.0 + proficient_count * 0.75) / total_concepts) * 100, 1
        )

    return ProgressSummary(
        total_subjects=len(subjects),
        total_concepts=total_concepts,
        mastery_distribution=mastery_dist,
        overall_mastery_percentage=overall_mastery,
        concepts_due_for_review=concepts_due,
        average_confidence=round(float(avg_confidence), 2),
        total_study_time_seconds=total_study_seconds,
        subject_breakdown=subjects,
    )


@router.get(
    "/due",
    response_model=list[ProgressResponse],
    summary="Get concepts due for review",
)
async def get_due_for_review(
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProgressResponse]:
    """
    Get concepts that are due for review according to the
    SM-2 spaced-repetition schedule, ordered by most overdue first.

    The Revision Agent uses this to build review sessions.
    """
    result = await db.execute(
        select(ProgressRecord)
        .where(
            ProgressRecord.user_id == current_user.id,
            ProgressRecord.next_review_at <= datetime.now(timezone.utc),
        )
        .order_by(ProgressRecord.next_review_at.asc())
        .limit(limit)
    )
    records = result.scalars().all()
    return [ProgressResponse.model_validate(r) for r in records]


@router.get(
    "/{subject}/{concept}",
    response_model=ProgressResponse,
    summary="Get progress for a specific concept",
)
async def get_concept_progress(
    subject: str,
    concept: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProgressResponse:
    """Get the progress record for a specific subject/concept pair."""
    result = await db.execute(
        select(ProgressRecord).where(
            ProgressRecord.user_id == current_user.id,
            ProgressRecord.subject == subject,
            ProgressRecord.concept == concept,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(
            status_code=404,
            detail=f"No progress record for {subject}/{concept}",
        )
    return ProgressResponse.model_validate(record)
