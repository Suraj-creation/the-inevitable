"""
P2 Vision Routes
=================
Implements all remaining P2 vision features as API endpoints:

1. Search (GET /search)                       — full-text search, Meilisearch + PG fallback
2. Metacognition (GET/POST /metacognition/*)  — session analysis, learning profile, mindfulness
3. Mastery Gate (POST /chapters/{id}/advance) — enforces mastery before chapter unlock
4. Collective Intelligence (/analytics/*)     — population-level struggle/mastery insights
5. Educator Teaching Signature (PUT/GET /educator/signature) — personalise DSP per educator

Vision refs:
  - Vision.md §XXIII (collective intelligence)
  - Core-functionalities §XXXIX (search)
  - Core-functionalities §XLIV (metacognition)
  - Core-functionalities §XIV (mastery gate)
  - Vision.md §XXV (educator as co-architect)
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.routes.auth import get_current_user

# ══════════════════════════════════════════════════════════════════
# 1.  SEARCH
# ══════════════════════════════════════════════════════════════════

search_router = APIRouter(prefix="/search", tags=["Search"])


@search_router.get("")
async def global_search(
    q: str = Query(..., min_length=2, description="Search query"),
    scope: str = Query(default="all", description="all | notes | chapters | sessions"),
    limit: int = Query(default=20, le=50),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Global full-text search across notes, chapters, and sessions.
    Uses Meilisearch when available, falls back to PostgreSQL FTS.
    """
    from app.services.search_service import search
    return await search(db=db, user_id=str(current_user.id), query=q, scope=scope, limit=limit)


# ══════════════════════════════════════════════════════════════════
# 2.  METACOGNITION
# ══════════════════════════════════════════════════════════════════

metacognition_router = APIRouter(prefix="/metacognition", tags=["Metacognition"])


class SessionAnalysisRequest(BaseModel):
    session_id: uuid.UUID | None = None
    duration_minutes: int = Field(default=30, ge=5)
    concepts_studied: list[str] = []
    confusion_events: int = 0
    messages_count: int = 0
    subject: str = "General"
    grade: int = 10


class MindfulnessRequest(BaseModel):
    duration_minutes: int = Field(default=5, ge=3, le=20)
    mood: str = "neutral"
    upcoming_subject: str = "general"


class ReflectionRequest(BaseModel):
    session_summary: str
    key_question: str = ""


@metacognition_router.post("/session/analyse")
async def analyse_session_metacognition(
    req: SessionAnalysisRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Analyse a completed learning session for metacognitive patterns.
    Returns actionable coaching on HOW the student learns best.
    """
    from app.agents.metacognition_agent import MetacognitionAgent
    agent = MetacognitionAgent(db=db, user_id=current_user.id)
    return await agent.analyse_session(
        session_duration_minutes=req.duration_minutes,
        concepts_studied=req.concepts_studied,
        confusion_events=req.confusion_events,
        messages_count=req.messages_count,
        subject=req.subject,
        grade=req.grade,
    )


@metacognition_router.get("/profile")
async def get_learning_profile(
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Build a comprehensive metacognitive learning profile from session history."""
    from app.agents.metacognition_agent import MetacognitionAgent
    agent = MetacognitionAgent(db=db, user_id=current_user.id)
    prefs = getattr(current_user, "preferences", {}) or {}

    # Pull basic stats from DB
    try:
        stats = await db.execute(
            text("SELECT COUNT(*), AVG(EXTRACT(EPOCH FROM (updated_at - created_at))/60) FROM learning_sessions WHERE user_id = :uid"),
            {"uid": str(current_user.id)},
        )
        row = stats.fetchone()
        total_sessions = row[0] or 0
        avg_min = float(row[1] or 30)
    except Exception:
        total_sessions, avg_min = 0, 30.0

    return await agent.build_learning_profile(
        grade=getattr(current_user, "grade", prefs.get("grade", 10)),
        subjects=[prefs.get("subject", "General")],
        avg_session_minutes=avg_min,
        total_sessions=total_sessions,
        mastered_concepts=[],
        struggled_concepts=[],
        pedagogy_preference=prefs.get("pedagogy_style", "adaptive"),
    )


@metacognition_router.post("/mindfulness")
async def get_mindfulness_session(
    req: MindfulnessRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Generate a personalised pre-study mindfulness session (Pranayama + Dharana)."""
    from app.agents.metacognition_agent import MetacognitionAgent
    agent = MetacognitionAgent(db=db, user_id=current_user.id)
    session = await agent.mindfulness_session(
        duration_minutes=req.duration_minutes,
        mood=req.mood,
        upcoming_subject=req.upcoming_subject,
    )
    return {"session": session, "duration_minutes": req.duration_minutes}


@metacognition_router.post("/reflect")
async def reflection_debrief(
    req: ReflectionRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """End-of-session metacognitive debrief — guided reflection questions."""
    from app.agents.metacognition_agent import MetacognitionAgent
    agent = MetacognitionAgent(db=db, user_id=current_user.id)
    debrief = await agent.reflection_debrief(
        session_summary=req.session_summary,
        key_question=req.key_question,
    )
    return {"debrief": debrief}


# ══════════════════════════════════════════════════════════════════
# 3.  MASTERY GATE
# ══════════════════════════════════════════════════════════════════

mastery_router = APIRouter(prefix="/chapters", tags=["Mastery Gate"])

MASTERY_THRESHOLD = 0.80  # 80% required to advance


@mastery_router.post("/{chapter_id}/advance")
async def advance_chapter(
    chapter_id: uuid.UUID,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Mastery Gate: enforce ≥80% mastery before unlocking the next chapter.
    Vision: "A chapter cannot be unlocked until the student demonstrates
    ≥80% mastery of current prerequisites."
    """
    try:
        # Get mastery score for this chapter
        result = await db.execute(
            text("""
                SELECT mastery_score, last_assessment_at
                FROM user_progress
                WHERE user_id = :uid AND chapter_id = :cid
                ORDER BY last_assessment_at DESC
                LIMIT 1
            """),
            {"uid": str(current_user.id), "cid": str(chapter_id)},
        )
        row = result.fetchone()
    except Exception:
        row = None

    if not row:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "gated": True,
                "reason": "No assessment data found for this chapter. Complete a practice session first.",
                "required_mastery": MASTERY_THRESHOLD,
                "current_mastery": 0.0,
            },
        )

    mastery_score = float(row[0] or 0)
    if mastery_score < MASTERY_THRESHOLD:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "gated": True,
                "reason": f"You need {MASTERY_THRESHOLD*100:.0f}% mastery to advance. "
                          f"You currently have {mastery_score*100:.1f}%.",
                "required_mastery": MASTERY_THRESHOLD,
                "current_mastery": mastery_score,
                "suggestion": "Complete more practice problems and revision to strengthen this chapter before advancing.",
            },
        )

    # Get next chapter
    try:
        next_ch = await db.execute(
            text("""
                SELECT c.id, c.title, c.chapter_number
                FROM chapters c
                WHERE c.subject_id = (SELECT subject_id FROM chapters WHERE id = :cid)
                  AND c.chapter_number > (SELECT chapter_number FROM chapters WHERE id = :cid)
                ORDER BY c.chapter_number ASC
                LIMIT 1
            """),
            {"cid": str(chapter_id)},
        )
        next_row = next_ch.fetchone()
    except Exception:
        next_row = None

    return {
        "unlocked": True,
        "mastery_score": mastery_score,
        "chapter_id": str(chapter_id),
        "next_chapter": {
            "id": str(next_row[0]),
            "title": next_row[1],
            "chapter_number": next_row[2],
        } if next_row else None,
        "message": f"🎉 Excellent! You've mastered this chapter with {mastery_score*100:.1f}% — unlocking the next chapter!",
    }


# ══════════════════════════════════════════════════════════════════
# 4.  COLLECTIVE INTELLIGENCE ANALYTICS
# ══════════════════════════════════════════════════════════════════

analytics_router = APIRouter(prefix="/analytics", tags=["Collective Analytics"])


@analytics_router.get("/collective/{grade}/{subject}")
async def collective_analytics(
    grade: int,
    subject: str,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Population-level learning analytics for a grade + subject.
    Shows which concepts students most struggle with and which they master easily.
    Available to all users — educators get richer views.
    """
    from app.services.collective_intelligence_service import get_subject_analytics
    role = getattr(current_user, "role", "student")
    analytics = await get_subject_analytics(db=db, grade=grade, subject=subject)
    if role == "student":
        # Students see simplified view
        return {
            "grade": f"Class {grade}",
            "subject": subject,
            "community_insight": analytics.get("population_insight", ""),
            "commonly_struggled": analytics.get("commonly_struggled", [])[:3],
        }
    return analytics


@analytics_router.post("/events/record")
async def record_learning_event(
    body: dict[str, Any],
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Record a learning event for collective intelligence.
    Called automatically by sub-agents on mastery/struggle detection.
    """
    from app.services.collective_intelligence_service import record_learning_event
    prefs = getattr(current_user, "preferences", {}) or {}
    await record_learning_event(
        db=db,
        grade=body.get("grade", prefs.get("grade", 10)),
        subject=body.get("subject", prefs.get("subject", "General")),
        concept=body.get("concept", ""),
        event_type=body.get("event_type", "struggled"),
        user_id=str(current_user.id),
    )
    return {"status": "recorded"}


# ══════════════════════════════════════════════════════════════════
# 5.  EDUCATOR TEACHING SIGNATURE
# ══════════════════════════════════════════════════════════════════

signature_router = APIRouter(prefix="/educator", tags=["Educator Signature"])


class TeachingSignatureRequest(BaseModel):
    philosophy: str = Field(..., min_length=50, description="Educator's teaching philosophy in their own words")
    preferred_analogies: list[str] = Field(default=[], description="Types of analogies educator prefers (sports, nature, cinema, etc.)")
    pace: str = Field(default="adaptive", description="slow | adaptive | fast")
    tone: str = Field(default="warm", description="warm | formal | challenging | Socratic")
    signature_phrases: list[str] = Field(default=[], description="Phrases this educator loves to use")
    cultural_context: str = Field(default="Indian (CBSE)", description="Primary cultural context")


@signature_router.put("/signature")
async def update_teaching_signature(
    req: TeachingSignatureRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Save the educator's teaching philosophy and style.
    This signature gets injected into the DSP when their students have sessions
    — personalising the AI tutor to reflect the teacher's authentic voice.
    Vision: "Teachers can train, inspire, and reshape the system's prompting
    layer with their own insights, philosophy, and feedback."
    """
    role = getattr(current_user, "role", "student")
    if role not in ("educator", "admin"):
        raise HTTPException(status_code=403, detail="Only educators can set a teaching signature.")

    signature = {
        "philosophy": req.philosophy,
        "preferred_analogies": req.preferred_analogies,
        "pace": req.pace,
        "tone": req.tone,
        "signature_phrases": req.signature_phrases,
        "cultural_context": req.cultural_context,
    }

    # Persist to user preferences
    try:
        await db.execute(
            text("""
                UPDATE users
                SET preferences = jsonb_set(
                    COALESCE(preferences, '{}'::jsonb),
                    '{teaching_signature}',
                    :sig::jsonb
                )
                WHERE id = :uid
            """),
            {"sig": __import__("json").dumps(signature), "uid": str(current_user.id)},
        )
        await db.commit()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not save signature: {exc}")

    # Generate DSP preview so educator can see how their signature affects the AI
    from app.services.llm_service import get_llm_service
    llm = get_llm_service()
    try:
        preview_resp = await llm.complete(
            messages=[{"role": "user", "content": f"Here is an educator's teaching philosophy:\n\"{req.philosophy}\"\n\nWrite 3-4 sentences showing how an AI tutor would sound if it adopted this educator's style and philosophy. Make it concrete — show a sample explanation of photosynthesis in this educator's authentic voice."}],
            task_type="creative",
            temperature=0.7,
            max_tokens=400,
        )
        dsp_preview = preview_resp.content
    except Exception:
        dsp_preview = "Preview unavailable. Your signature has been saved and will influence student sessions."

    return {
        "saved": True,
        "signature": signature,
        "dsp_preview": dsp_preview,
        "message": "Your teaching signature is now live. Student AI sessions will reflect your philosophy.",
    }


@signature_router.get("/signature")
async def get_teaching_signature(
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get the current educator's teaching signature."""
    prefs = getattr(current_user, "preferences", {}) or {}
    sig = prefs.get("teaching_signature", {})
    return {
        "signature": sig,
        "is_set": bool(sig),
        "user_id": str(current_user.id),
    }
