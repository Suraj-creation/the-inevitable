"""
Collective Intelligence Service
=================================
Vision.md §XXIII: "Massive Collective Datasets aggregated anonymously from
millions of learners. Evolving Human-Like Thinking — agents learn patterns of
reasoning, creativity, and decision-making."

What this does:
- Aggregates anonymized mastery/struggle patterns across users by grade + subject
- Produces population-level insights injected into DSP as context
- Surfaces "70% of Class 10 students struggle with X" to help individual tutoring
- Available to educators via analytics routes
- All data is ANONYMISED — no PII stored in aggregates

Architecture:
  write:  session_ended → extract_learning_events → store in CollectiveMetric table
  read:   get_population_context(grade, subject) → used by dsp_service
"""

from __future__ import annotations

from typing import Any

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger()

# ── Concept-level struggle/mastery tracking ────────────────────────


async def record_learning_event(
    *,
    db: AsyncSession,
    grade: int,
    subject: str,
    concept: str,
    event_type: str,  # "struggled" | "mastered" | "skipped" | "revisited"
    user_id: str | None = None,  # stored but not leaked in aggregates
) -> None:
    """
    Record an anonymised learning event for collective intelligence.
    Called after each sub-agent interaction or session end.
    """
    try:
        await db.execute(
            text("""
                INSERT INTO collective_metrics (grade, subject, concept, event_type, occurred_at)
                VALUES (:grade, :subject, :concept, :event_type, NOW())
                ON CONFLICT DO NOTHING
            """),
            {"grade": grade, "subject": subject, "concept": concept, "event_type": event_type},
        )
        await db.commit()
    except Exception as exc:
        # Table may not exist yet — silently skip
        logger.debug("collective_intel.record_skipped", reason=str(exc)[:120])


async def get_population_context(
    *,
    db: AsyncSession,
    grade: int,
    subject: str,
    top_n: int = 5,
) -> dict[str, Any]:
    """
    Get population-level struggle/mastery statistics for a grade + subject.
    Returns a dict safe to inject into a DSP system prompt.
    """
    try:
        # Top struggled concepts
        struggled_result = await db.execute(
            text("""
                SELECT concept, COUNT(*) as cnt
                FROM collective_metrics
                WHERE grade = :grade AND subject = :subject AND event_type = 'struggled'
                GROUP BY concept
                ORDER BY cnt DESC
                LIMIT :n
            """),
            {"grade": grade, "subject": subject, "n": top_n},
        )
        struggled = [{"concept": r[0], "count": r[1]} for r in struggled_result.fetchall()]

        # Top mastered concepts
        mastered_result = await db.execute(
            text("""
                SELECT concept, COUNT(*) as cnt
                FROM collective_metrics
                WHERE grade = :grade AND subject = :subject AND event_type = 'mastered'
                GROUP BY concept
                ORDER BY cnt DESC
                LIMIT :n
            """),
            {"grade": grade, "subject": subject, "n": top_n},
        )
        mastered = [{"concept": r[0], "count": r[1]} for r in mastered_result.fetchall()]

        return {
            "grade": grade,
            "subject": subject,
            "commonly_struggled": struggled,
            "commonly_mastered": mastered,
            "population_insight": _format_population_insight(struggled, mastered),
        }
    except Exception as exc:
        logger.debug("collective_intel.query_skipped", reason=str(exc)[:120])
        return {"grade": grade, "subject": subject, "population_insight": ""}


def _format_population_insight(
    struggled: list[dict],
    mastered: list[dict],
) -> str:
    """Format population context as a natural-language string for DSP injection."""
    parts = []
    if struggled:
        top = [s["concept"] for s in struggled[:3]]
        parts.append(f"Many Class students struggle with: {', '.join(top)}. Give extra care to these.")
    if mastered:
        top = [m["concept"] for m in mastered[:3]]
        parts.append(f"Students typically find these straightforward: {', '.join(top)}.")
    return " ".join(parts)


# ── SQL migration helper ───────────────────────────────────────────

COLLECTIVE_METRICS_DDL = """
CREATE TABLE IF NOT EXISTS collective_metrics (
    id          BIGSERIAL PRIMARY KEY,
    grade       SMALLINT NOT NULL,
    subject     TEXT NOT NULL,
    concept     TEXT NOT NULL,
    event_type  TEXT NOT NULL CHECK (event_type IN ('struggled','mastered','skipped','revisited')),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_cm_grade_subject ON collective_metrics (grade, subject);
"""


async def ensure_collective_metrics_table(db: AsyncSession) -> None:
    """Create collective_metrics table if not exists (called at startup)."""
    try:
        await db.execute(text(COLLECTIVE_METRICS_DDL))
        await db.commit()
        logger.info("collective_intel.table_ready")
    except Exception as exc:
        logger.warning("collective_intel.table_create_failed", error=str(exc)[:120])


# ── Analytics API helper ───────────────────────────────────────────

async def get_subject_analytics(
    *,
    db: AsyncSession,
    grade: int,
    subject: str,
) -> dict[str, Any]:
    """Full analytics view for a grade+subject — used by educator analytics route."""
    ctx = await get_population_context(db=db, grade=grade, subject=subject, top_n=10)

    try:
        total_result = await db.execute(
            text("SELECT COUNT(*) FROM collective_metrics WHERE grade=:g AND subject=:s"),
            {"g": grade, "s": subject},
        )
        total = total_result.scalar() or 0
    except Exception:
        total = 0

    return {
        **ctx,
        "total_learning_events": total,
        "grade": f"Class {grade}",
        "subject": subject,
    }
