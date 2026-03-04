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
from datetime import datetime, timedelta, timezone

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
from app.schemas.schemas import ProgressResponse, ProgressSummary, ReviewSubmission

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
    return [_to_response(r) for r in records]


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
    return [_to_response(r) for r in records]


def _sm2_update(record: ProgressRecord, quality: int) -> None:
    """
    Apply the SM-2 spaced-repetition algorithm to update a progress record.

    Quality scale:
        0 - Complete blackout
        1 - Incorrect; upon seeing, remembered (Again)
        2 - Incorrect; the correct answer seemed easy to recall
        3 - Correct answer recalled with serious difficulty (Hard)
        4 - Correct answer after hesitation (Good)
        5 - Perfect response (Easy)
    """
    quality = max(0, min(5, quality))

    # Update ease factor (EF)
    ef = record.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    record.ease_factor = max(1.3, ef)

    if quality < 3:
        # Failed — reset interval to 1 day
        record.review_interval_days = 1
    else:
        if record.review_interval_days <= 1:
            record.review_interval_days = 1
        elif record.review_interval_days == 1:
            record.review_interval_days = 6
        else:
            record.review_interval_days = round(record.review_interval_days * record.ease_factor)

    record.next_review_at = datetime.now(timezone.utc) + timedelta(days=record.review_interval_days)

    # Update mastery level heuristic based on confidence + interval
    record.practice_count += 1
    if quality >= 4:
        record.confidence_score = min(1.0, record.confidence_score + 0.1)
    elif quality >= 3:
        record.confidence_score = min(1.0, record.confidence_score + 0.03)
    else:
        record.confidence_score = max(0.0, record.confidence_score - 0.15)
        record.error_count += 1

    # Derive mastery level from confidence
    c = record.confidence_score
    if c >= 0.9:
        record.mastery_level = MasteryLevel.MASTERED
    elif c >= 0.7:
        record.mastery_level = MasteryLevel.PROFICIENT
    elif c >= 0.4:
        record.mastery_level = MasteryLevel.DEVELOPING
    elif c > 0:
        record.mastery_level = MasteryLevel.BEGINNER
    else:
        record.mastery_level = MasteryLevel.NOT_STARTED


def _to_response(record: ProgressRecord) -> ProgressResponse:
    """Convert a ProgressRecord ORM model to the API response schema."""
    return ProgressResponse(
        id=record.id,
        subject=record.subject,
        concept=record.concept,
        mastery_level=record.mastery_level.value if hasattr(record.mastery_level, 'value') else str(record.mastery_level),
        confidence_score=record.confidence_score,
        practice_count=record.practice_count,
        error_count=record.error_count,
        ease_factor=record.ease_factor,
        review_interval_days=record.review_interval_days,
        next_review_at=record.next_review_at,
        total_attempts=record.practice_count,
        correct_attempts=max(0, record.practice_count - record.error_count),
        updated_at=record.updated_at if hasattr(record, 'updated_at') else None,
    )


@router.post(
    "/review",
    response_model=ProgressResponse,
    summary="Submit a spaced-repetition review rating",
)
async def submit_review(
    body: ReviewSubmission,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProgressResponse:
    """
    Submit a review quality rating for a concept using the SM-2 algorithm.

    The quality parameter controls the next review interval:
    - 1 (Again): Reset interval to 1 day
    - 3 (Hard): Short interval increase
    - 4 (Good): Normal interval increase
    - 5 (Easy): Longer interval increase
    """
    result = await db.execute(
        select(ProgressRecord).where(
            ProgressRecord.id == body.record_id,
            ProgressRecord.user_id == current_user.id,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Progress record not found")

    _sm2_update(record, body.quality)
    await db.commit()
    await db.refresh(record)
    return _to_response(record)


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
    return _to_response(record)
