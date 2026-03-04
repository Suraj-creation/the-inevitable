"""
Progress & Scheduling Tasks
=============================
Periodic Celery tasks for:

1. Spaced Repetition Review Scheduling (daily scan for due concepts)
2. Aggregate Metrics Computation (educator dashboard data)
3. Session Cleanup (expire inactive sessions)
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from celery import shared_task

logger = logging.getLogger(__name__)


# ── Spaced Repetition Review Notifications ───────────────────────


@shared_task(
    name="app.tasks.progress_tasks.scan_due_reviews",
    max_retries=1,
)
def scan_due_reviews() -> dict[str, Any]:
    """
    Periodic task (run daily via Celery Beat) to identify users
    with concepts due for review and optionally trigger notifications.

    Schedule: Every day at 06:00 UTC
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_scan_due_reviews_async())
    finally:
        loop.close()


async def _scan_due_reviews_async() -> dict[str, Any]:
    """Find all users with overdue review items."""
    from sqlalchemy import func, select

    from app.core.database import async_session_factory
    from app.models.models import ProgressRecord

    now = datetime.now(timezone.utc)

    async with async_session_factory() as db:
        # Count users with overdue reviews
        result = await db.execute(
            select(
                ProgressRecord.user_id,
                func.count(ProgressRecord.id).label("due_count"),
            )
            .where(ProgressRecord.next_review_at <= now)
            .group_by(ProgressRecord.user_id)
        )
        users_with_due = result.all()

        total_due = sum(row.due_count for row in users_with_due)
        user_count = len(users_with_due)

        logger.info(
            f"Due review scan: {total_due} concepts across {user_count} users"
        )

        # In future: send push notifications or emails
        # For now, the frontend polls GET /progress/due-for-review

    return {
        "total_due_concepts": total_due,
        "users_with_due_reviews": user_count,
        "scanned_at": now.isoformat(),
    }


# ── Aggregate Metrics Computation ────────────────────────────────


@shared_task(
    name="app.tasks.progress_tasks.compute_aggregate_metrics",
    max_retries=2,
    default_retry_delay=300,
)
def compute_aggregate_metrics() -> dict[str, Any]:
    """
    Periodic task to compute aggregate metrics for the educator dashboard.

    Computes:
    - Average mastery per subject
    - Active user count (last 7 days)
    - Most common weak concepts
    - Practice completion rates

    Schedule: Every 6 hours
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_compute_metrics_async())
    finally:
        loop.close()


async def _compute_metrics_async() -> dict[str, Any]:
    """Async aggregate computation."""
    from sqlalchemy import func, select

    from app.core.database import async_session_factory
    from app.models.models import (
        LearningSession,
        PracticeSet,
        ProgressRecord,
        User,
    )

    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    async with async_session_factory() as db:
        # Active users (sessions in last 7 days)
        active_result = await db.execute(
            select(func.count(func.distinct(LearningSession.user_id)))
            .where(LearningSession.created_at >= week_ago)
        )
        active_users = active_result.scalar() or 0

        # Total sessions this week
        session_count_result = await db.execute(
            select(func.count(LearningSession.id))
            .where(LearningSession.created_at >= week_ago)
        )
        total_sessions = session_count_result.scalar() or 0

        # Average mastery by subject
        mastery_result = await db.execute(
            select(
                ProgressRecord.subject,
                func.avg(ProgressRecord.confidence_score).label("avg_confidence"),
                func.count(ProgressRecord.id).label("concept_count"),
            )
            .where(ProgressRecord.practice_count > 0)
            .group_by(ProgressRecord.subject)
        )
        subject_metrics = [
            {
                "subject": row.subject,
                "avg_confidence": round(float(row.avg_confidence), 3),
                "concept_count": row.concept_count,
            }
            for row in mastery_result.all()
        ]

        # Practice completion rate
        practice_result = await db.execute(
            select(
                func.count(PracticeSet.id).label("total"),
                func.sum(
                    func.cast(
                        PracticeSet.completed_problems >= PracticeSet.total_problems,
                        type_=func.integer if hasattr(func, 'integer') else None,
                    )
                ).label("completed"),
            )
            .where(PracticeSet.created_at >= week_ago)
        )
        practice_row = practice_result.first()
        practice_total = practice_row.total if practice_row else 0
        practice_completed = practice_row.completed if practice_row else 0

        # Weakest concepts across all users
        weak_result = await db.execute(
            select(
                ProgressRecord.subject,
                ProgressRecord.concept,
                func.avg(ProgressRecord.confidence_score).label("avg_conf"),
            )
            .where(ProgressRecord.practice_count >= 2)
            .group_by(ProgressRecord.subject, ProgressRecord.concept)
            .order_by(func.avg(ProgressRecord.confidence_score).asc())
            .limit(10)
        )
        weak_concepts = [
            {
                "subject": row.subject,
                "concept": row.concept,
                "avg_confidence": round(float(row.avg_conf), 3),
            }
            for row in weak_result.all()
        ]

        metrics = {
            "computed_at": now.isoformat(),
            "active_users_7d": active_users,
            "total_sessions_7d": total_sessions,
            "subject_metrics": subject_metrics,
            "practice_total_7d": practice_total,
            "practice_completed_7d": practice_completed or 0,
            "weakest_concepts": weak_concepts,
        }

        # Store in collective_metrics table if it exists
        try:
            from sqlalchemy import text

            await db.execute(
                text(
                    "INSERT INTO collective_metrics (metric_name, metric_value, computed_at) "
                    "VALUES (:name, :val, :ts) "
                    "ON CONFLICT (metric_name) DO UPDATE "
                    "SET metric_value = :val, computed_at = :ts"
                ),
                {
                    "name": "dashboard_aggregate",
                    "val": str(metrics),
                    "ts": now,
                },
            )
            await db.commit()
        except Exception as exc:
            logger.debug(f"collective_metrics store skipped: {exc}")

        logger.info(
            f"Aggregate metrics computed: "
            f"{active_users} active users, "
            f"{len(subject_metrics)} subjects"
        )

    return metrics


# ── Session Cleanup ──────────────────────────────────────────────


@shared_task(
    name="app.tasks.progress_tasks.cleanup_stale_sessions",
    max_retries=1,
)
def cleanup_stale_sessions(inactive_hours: int = 24) -> dict[str, Any]:
    """
    Mark sessions that have been inactive for > N hours as 'completed'.

    Schedule: Every 12 hours
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(
            _cleanup_sessions_async(inactive_hours)
        )
    finally:
        loop.close()


async def _cleanup_sessions_async(inactive_hours: int) -> dict[str, Any]:
    """Async session cleanup."""
    from sqlalchemy import func, select, update

    from app.core.database import async_session_factory
    from app.models.models import LearningSession, SessionStatus

    cutoff = datetime.now(timezone.utc) - timedelta(hours=inactive_hours)

    async with async_session_factory() as db:
        # Find stale active sessions
        result = await db.execute(
            select(func.count(LearningSession.id))
            .where(
                LearningSession.status == SessionStatus.ACTIVE,
                LearningSession.updated_at < cutoff,
            )
        )
        stale_count = result.scalar() or 0

        if stale_count > 0:
            await db.execute(
                update(LearningSession)
                .where(
                    LearningSession.status == SessionStatus.ACTIVE,
                    LearningSession.updated_at < cutoff,
                )
                .values(status=SessionStatus.COMPLETED)
            )
            await db.commit()

        logger.info(f"Cleaned up {stale_count} stale sessions")

    return {"stale_sessions_closed": stale_count}
