"""
Progress Service
=================
Business logic for learning progress tracking and spaced repetition.

Implements the SM-2 algorithm for optimal review scheduling:
- Ease Factor (EF) adjusted per review quality
- Inter-repetition intervals calculated dynamically
- Mastery levels promoted/demoted based on performance

Feeds into:
- Revision Agent (what to review next)
- Practice Mode Agent (difficulty calibration)
- Analytics dashboard (mastery heatmaps)
"""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import MasteryLevel, ProgressRecord

logger = structlog.get_logger(__name__)

# SM-2 Algorithm Constants
MIN_EASE_FACTOR = 1.3
DEFAULT_EASE_FACTOR = 2.5
INITIAL_INTERVAL_DAYS = 1


def _sm2_update(
    quality: int,
    current_ease: float,
    current_interval: int,
    repetition_count: int,
) -> tuple[float, int]:
    """
    SM-2 spaced repetition algorithm.

    Args:
        quality: Answer quality (0-5 scale)
            0: Complete blackout
            1: Incorrect but recognized correct answer
            2: Incorrect but seemed easy to recall
            3: Correct with serious difficulty
            4: Correct with some hesitation
            5: Perfect response
        current_ease: Current ease factor
        current_interval: Current interval in days
        repetition_count: Number of successful repetitions

    Returns:
        (new_ease_factor, new_interval_days)
    """
    # Update ease factor
    new_ease = current_ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ease = max(MIN_EASE_FACTOR, new_ease)

    # Calculate new interval
    if quality < 3:
        # Failed — reset interval
        new_interval = INITIAL_INTERVAL_DAYS
    elif repetition_count == 0:
        new_interval = 1
    elif repetition_count == 1:
        new_interval = 6
    else:
        new_interval = math.ceil(current_interval * new_ease)

    return new_ease, new_interval


def _quality_from_correctness(is_correct: bool, response_time_ms: int | None = None) -> int:
    """
    Convert a practice answer result into SM-2 quality score (0-5).

    Factors:
    - Correctness (primary)
    - Response time (secondary — fast correct = higher quality)
    """
    if not is_correct:
        return 1  # Incorrect but still reviewing
    if response_time_ms is not None and response_time_ms < 5000:
        return 5  # Fast and correct
    if response_time_ms is not None and response_time_ms < 15000:
        return 4  # Moderate speed
    return 3  # Correct but slow


def _mastery_from_confidence(
    confidence: float,
    practice_count: int,
    error_count: int,
) -> MasteryLevel:
    """
    Determine mastery level from aggregate metrics.

    Levels:
    - NOT_STARTED: No practice yet
    - LEARNING: Low confidence or high error rate
    - PRACTICING: Building confidence
    - PROFICIENT: Consistently correct
    - MASTERED: High confidence + many repetitions + low errors
    """
    if practice_count == 0:
        return MasteryLevel.NOT_STARTED

    error_rate = error_count / practice_count if practice_count > 0 else 0

    if confidence >= 0.9 and practice_count >= 5 and error_rate < 0.1:
        return MasteryLevel.MASTERED
    elif confidence >= 0.7 and error_rate < 0.25:
        return MasteryLevel.PROFICIENT
    elif confidence >= 0.4:
        return MasteryLevel.DEVELOPING
    else:
        return MasteryLevel.BEGINNER


class ProgressService:
    """Manages learning progress records and spaced repetition scheduling."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create(
        self,
        user_id: uuid.UUID,
        subject: str,
        concept: str,
    ) -> ProgressRecord:
        """Get existing progress record or create a new one."""
        result = await self.db.execute(
            select(ProgressRecord).where(
                ProgressRecord.user_id == user_id,
                ProgressRecord.subject == subject,
                ProgressRecord.concept == concept,
            )
        )
        record = result.scalar_one_or_none()

        if record is None:
            record = ProgressRecord(
                user_id=user_id,
                subject=subject,
                concept=concept,
                mastery_level=MasteryLevel.NOT_STARTED,
                confidence_score=0.0,
            )
            self.db.add(record)
            await self.db.flush()
            await self.db.refresh(record)

        return record

    async def update_from_practice(
        self,
        user_id: uuid.UUID,
        subject: str,
        concept: str,
        is_correct: bool,
        response_time_ms: int | None = None,
    ) -> ProgressRecord:
        """
        Update progress after a practice attempt.

        Flow:
        1. Get or create progress record
        2. Update practice/error counts
        3. Recalculate confidence score (exponential moving average)
        4. Run SM-2 algorithm for review scheduling
        5. Determine new mastery level
        """
        record = await self.get_or_create(user_id, subject, concept)

        # Update counts
        record.practice_count += 1
        if not is_correct:
            record.error_count += 1

        # Update confidence (exponential moving average, alpha=0.3)
        alpha = 0.3
        outcome = 1.0 if is_correct else 0.0
        record.confidence_score = (
            alpha * outcome + (1 - alpha) * record.confidence_score
        )

        # SM-2 spaced repetition
        quality = _quality_from_correctness(is_correct, response_time_ms)
        new_ease, new_interval = _sm2_update(
            quality=quality,
            current_ease=record.ease_factor,
            current_interval=record.review_interval_days,
            repetition_count=record.practice_count,
        )
        record.ease_factor = new_ease
        record.review_interval_days = new_interval
        record.next_review_at = datetime.now(timezone.utc) + timedelta(
            days=new_interval
        )

        # Determine mastery level
        record.mastery_level = _mastery_from_confidence(
            record.confidence_score,
            record.practice_count,
            record.error_count,
        )

        await self.db.flush()
        await self.db.refresh(record)

        logger.info(
            "progress_updated",
            user_id=str(user_id),
            subject=subject,
            concept=concept,
            mastery=record.mastery_level.value,
            confidence=round(record.confidence_score, 3),
            next_review=str(record.next_review_at),
        )

        return record

    async def get_due_concepts(
        self,
        user_id: uuid.UUID,
        limit: int = 10,
    ) -> list[ProgressRecord]:
        """Get concepts due for review, ordered by most overdue."""
        result = await self.db.execute(
            select(ProgressRecord)
            .where(
                ProgressRecord.user_id == user_id,
                ProgressRecord.next_review_at <= datetime.now(timezone.utc),
            )
            .order_by(ProgressRecord.next_review_at.asc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_weak_concepts(
        self,
        user_id: uuid.UUID,
        subject: str | None = None,
        limit: int = 10,
    ) -> list[ProgressRecord]:
        """
        Get concepts with lowest mastery/confidence for targeted practice.
        Used by the Practice Mode Agent for remediation.
        """
        query = select(ProgressRecord).where(
            ProgressRecord.user_id == user_id,
            ProgressRecord.practice_count > 0,
        )
        if subject:
            query = query.where(ProgressRecord.subject == subject)

        query = (
            query.order_by(ProgressRecord.confidence_score.asc())
            .limit(limit)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())
