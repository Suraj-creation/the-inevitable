"""
Speech Companion & Global Education Integration Service
=========================================================
Implements TWO interconnected vision features:

1. PUBLIC SPEECH & MEETING COMPANION (Core-functionalities §XLV)
   "An AI-powered companion for public speaking, meetings, and
   professional conversations that assists in real-time."
   - Point reminder before/during speeches from user's Vision Storehouse
   - Live suggestion from personal knowledge base
   - Gap detection (missed points alert)
   - Post-meeting summary and core learning extraction
   - Integration with Portfolio & Vision Storehouse

2. GLOBAL EDUCATION INTEGRATION MODULE (Core-functionalities §XXXIV)
   "Studies, analyses, compiles, and integrates the best practices
   from every education system across the globe."
   - Global curriculum database insights
   - Comparative analysis of education approaches
   - Wisdom extraction from traditions
   - Two-batch system: National (India) + International (Global)
   - Living Global Knowledge Repository

Vision.md §XLV, §XVIII, §XIII
"""

from __future__ import annotations

import json
from typing import Any

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()

SPEECH_SYSTEM = """\
You are a Public Speech and Meeting Companion.
Your role: help the user communicate with maximum clarity, confidence, and impact.

You have access to the user's personal Vision Storehouse — their documented thoughts,
insights, and reflections on various topics. You surface the RIGHT insight at the RIGHT moment.

Your three commitments:
1. PREPARE — Help structure any speech or meeting agenda comprehensively
2. ACCOMPANY — During the conversation, surface relevant points from their knowledge base
3. SYNTHESIZE — After the meeting, extract core learnings and log them permanently

Always respect the user's authentic voice — you enhance it, don't replace it.
"""

GLOBAL_EDUCATION_SYSTEM = """\
You are the Global Education Integration Engine.
Your mission: synthesize the best educational wisdom from every civilization and system.

You draw from:
- Finland's equity-focused education model
- Japan's perseverance and mastery philosophy (shokunin)
- India's ancient gurukul system and NEP 2020  
- Germany's dual education system (apprenticeship + academia)
- Korea's exam culture (and its lessons and cautions)
- Ancient Greece: Socratic method, liberal arts
- Islamic Golden Age: mastery of multiple disciplines as a duty
- Indigenous wisdom: holistic, nature-connected learning

Always provide SYNTHESIS, not just description. Extract the PRINCIPLE,
not just the practice. Show how different systems' best elements can
be integrated for the vision of The Inevitable.
"""


# ═══════════════════════════════════════════════════════════════
# SPEECH COMPANION
# ═══════════════════════════════════════════════════════════════


async def prepare_speech(
    *,
    topic: str,
    audience: str,
    duration_minutes: int,
    key_points: list[str],
    user_id: str,
    db: AsyncSession,
) -> dict[str, Any]:
    """
    Comprehensive speech preparation.
    Pulls from user's Vision Storehouse for personal insights.
    """
    # Pull user's documented thoughts on this topic
    personal_insights = await _get_user_portfolio_insights(
        db=db, user_id=user_id, topic=topic
    )
    
    llm = get_llm_service()
    prompt = f"""Prepare a comprehensive speech guide.

Topic: {topic}
Audience: {audience}
Duration: {duration_minutes} minutes
Key Points to Cover: {', '.join(key_points)}
Personal Insights from User's Portfolio: {personal_insights[:500] or "Not yet documented"}

Return JSON:
{{
  "speech_structure": {{
    "opening": {{
      "duration_seconds": 60,
      "technique": "hook|story|question|statistic",
      "draft_opening": "Suggested opening line that feels authentic",
      "personal_connection": "How to make this personal from Day 1"
    }},
    "sections": [
      {{
        "title": "Section name",
        "duration_minutes": 3,
        "key_message": "One-sentence core message",
        "supporting_points": ["2-3 supporting points"],
        "personal_insight_to_use": "Specific insight from their portfolio or suggest what to document",
        "transition": "How to flow into the next section"
      }}
    ],
    "closing": {{
      "duration_seconds": 60,
      "technique": "call-to-action|question|memorable-phrase|callback-to-opening",
      "draft_closing": "Suggested closing that leaves an impression"
    }}
  }},
  "real_time_reminder_card": [
    "Ultra-concise reminders the speaker can glance at mid-speech"
  ],
  "qa_preparation": [
    "5 likely questions and brief answer frameworks"
  ],
  "body_language_tips": ["3 specific, actionable body language cues for this audience"],
  "vocal_tips": "Specific guidance on pace, pauses, and modulation for this topic"
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": SPEECH_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.65,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.content)
    except Exception as exc:
        logger.error("speech.prepare_failed", error=str(exc))
        return {
            "speech_structure": {
                "opening": {"draft_opening": f"Today I want to talk about something that matters deeply: {topic}"},
                "sections": [{"title": p, "key_message": p, "supporting_points": []} for p in key_points],
                "closing": {"draft_closing": "Remember: every action begins with a decision. Today, make yours."},
            },
            "real_time_reminder_card": key_points,
        }


async def live_speech_assistant(
    *,
    topic: str,
    current_point: str,
    user_id: str,
    db: AsyncSession,
) -> dict[str, Any]:
    """
    Real-time speech assistant — surfaces relevant points from user's knowledge base.
    """
    personal_insights = await _get_user_portfolio_insights(db=db, user_id=user_id, topic=current_point)
    llm = get_llm_service()
    prompt = f"""The speaker is currently talking about: "{current_point}"
Overall topic: "{topic}"
Personal documented insights on this: {personal_insights[:400] or 'None yet'}

Generate real-time assistance:
1. Surface 1-2 personal insights they might want to reference
2. Suggest the strongest next point to make
3. Note if any key point has been missed
4. Suggest a powerful question to pose to the audience right now
5. Quick body language reminder for this moment

Be CONCISE — this is real-time assistance. Each item: max 1 sentence."""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": SPEECH_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="fast",
            temperature=0.5,
            max_tokens=400,
        )
        return {"assistance": resp.content, "current_point": current_point}
    except Exception as exc:
        return {"assistance": f"Stay on {current_point}. Make eye contact. Pause for effect.", "current_point": current_point}


async def meeting_summary(
    *,
    meeting_transcript: str,
    meeting_topic: str,
    attendees: list[str],
    user_id: str,
    db: AsyncSession,
) -> dict[str, Any]:
    """
    Post-meeting: extract core learnings, action items, and log to Identical Agent.
    """
    llm = get_llm_service()
    prompt = f"""Extract core learnings and action items from this meeting.

Meeting Topic: {meeting_topic}
Attendees: {', '.join(attendees)}
Transcript excerpt: {meeting_transcript[:2000]}

Return JSON:
{{
  "core_learning": "The single most important insight from this entire meeting (2 sentences)",
  "key_decisions": ["List of decisions made"],
  "action_items": [
    {{
      "action": "What needs to be done",
      "owner": "Who is responsible",
      "deadline": "When by"
    }}
  ],
  "questions_raised": ["Unanswered questions that need follow-up"],
  "insights_for_storehouse": ["Insights worth permanently storing in Vision Storehouse"],
  "what_to_do_differently": "One thing to improve for next similar meeting",
  "gratitude_note": "One thing to appreciate from this interaction"
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": SPEECH_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.4,
            max_tokens=1000,
            response_format={"type": "json_object"},
        )
        result = json.loads(resp.content)
        # Auto-log core learning to portfolio
        await _log_meeting_insight(db=db, user_id=user_id, topic=meeting_topic, insight=result.get("core_learning", ""))
        return result
    except Exception as exc:
        logger.error("speech.meeting_summary_failed", error=str(exc))
        return {"core_learning": "Meeting completed.", "action_items": [], "key_decisions": []}


# ═══════════════════════════════════════════════════════════════
# GLOBAL EDUCATION INTEGRATION 
# ═══════════════════════════════════════════════════════════════


async def compare_education_systems(
    *,
    aspect: str,  # pedagogy|curriculum|assessment|equity|teacher_training|early_childhood
    systems: list[str] | None = None,
) -> dict[str, Any]:
    """
    Comparative analysis of global education systems on a specific aspect.
    Core-functionalities §XXXIV.
    """
    llm = get_llm_service()
    default_systems = ["Finland", "India (NEP 2020)", "Japan", "Germany", "South Korea", "Ancient Gurukul", "Ancient Greece"]
    systems_to_compare = systems or default_systems

    prompt = f"""Comparative analysis of global education systems on: {aspect}

Systems to compare: {', '.join(systems_to_compare)}

Return JSON:
{{
  "aspect": "{aspect}",
  "system_analyses": [
    {{
      "system": "System name",
      "country_context": "Brief context (1 sentence)",
      "approach": "Their approach to {aspect}",
      "key_innovation": "What makes their approach unique",
      "proven_outcomes": "Evidence of what works",
      "limitations": "What doesn't work or doesn't transfer",
      "wisdom_principle": "The underlying principle that can be extracted"
    }}
  ],
  "synthesis": {{
    "universal_principles": ["Principles that appear across ALL effective systems"],
    "indian_context_adaptation": "How the best elements can be adapted for India",
    "what_the_inevitable_adopts": "What this platform adopts from this global analysis",
    "paradigm_shift_needed": "What fundamental shift in thinking this comparison reveals"
  }},
  "recommended_reading": ["1-2 specific books or reports for deeper exploration"]
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": GLOBAL_EDUCATION_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.55,
            max_tokens=2500,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.content)
    except Exception as exc:
        logger.error("global_edu.compare_failed", error=str(exc))
        return {"aspect": aspect, "error": str(exc), "system_analyses": []}


async def wisdom_tradition_curriculum(
    *,
    tradition: str,  # vedic|greek|islamic|confucian|indigenous|western_modern
    subject: str,
    grade: int,
) -> dict[str, Any]:
    """
    Extract curriculum insights from a specific wisdom tradition for a subject.
    How would the Gurukul teach Physics? How did Islamic scholars approach Biology?
    """
    llm = get_llm_service()
    prompt = f"""Extract curriculum insights from {tradition} tradition for teaching {subject} to Class {grade}.

How would the {tradition} tradition approach teaching this subject?

Return JSON:
{{
  "tradition": "{tradition}",
  "subject": "{subject}",
  "core_teaching_philosophy": "The tradition's fundamental approach to learning this subject",
  "unique_methods": [
    {{
      "method": "Teaching method name",
      "description": "How it works",
      "modern_adaptation": "How to use this in a modern classroom today"
    }}
  ],
  "what_is_missing_today": "What the modern curriculum has lost compared to this tradition",
  "what_to_preserve_from_modern": "What modern education rightly improved upon",
  "synthesis_recommendation": "The ideal synthesis for an Indian student in Class {grade}",
  "key_texts_or_sources": ["Primary sources or references from this tradition on learning"]
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": GLOBAL_EDUCATION_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.65,
            max_tokens=1200,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.content)
    except Exception as exc:
        logger.error("global_edu.wisdom_failed", error=str(exc))
        return {"tradition": tradition, "subject": subject, "error": str(exc)}


async def global_benchmark_report(
    *, subject: str, grade: int
) -> dict[str, Any]:
    """
    What has humanity achieved in this subject at this level globally?
    'Documents humanity's optimum achievement in each domain.' (Core-functionalities §XXXIV)
    """
    llm = get_llm_service()
    prompt = f"""Generate a 'Global Benchmark' report for {subject} at Class {grade} level.

What represents the BEST in the world for teaching and learning {subject} at this age?

Return JSON:
{{
  "subject": "{subject}",
  "grade": "Class {grade}",
  "world_class_standard": "What does a Class {grade} student know in the world's top education systems?",
  "india_ncert_standard": "What does NCERT currently offer at this level?",
  "gap_analysis": "What are Indian students typically missing vs world-class standard?",
  "exemplary_programs": [
    {{
      "program": "Name of exemplary school/curriculum/method",
      "country": "Country",
      "what_they_do_differently": "Specific difference",
      "outcome": "Proven outcome"
    }}
  ],
  "curriculum_recommendations": [
    "Specific additions or modifications to bring {subject} at Class {grade} to world-class level"
  ],
  "inspiring_examples": [
    "Examples of students at this level who achieved remarkable things in {subject}"
  ]
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": GLOBAL_EDUCATION_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.55,
            max_tokens=1800,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.content)
    except Exception as exc:
        logger.error("global_edu.benchmark_failed", error=str(exc))
        return {"subject": subject, "grade": f"Class {grade}", "error": str(exc)}


# ─── Helpers ────────────────────────────────────────────────────

async def _get_user_portfolio_insights(
    *, db: AsyncSession, user_id: str, topic: str
) -> str:
    """Pull relevant insights from user's portfolio for this topic."""
    try:
        rows = await db.execute(
            text("""
                SELECT content FROM portfolio_entries
                WHERE user_id = :uid
                  AND to_tsvector('english', coalesce(title,'') || ' ' || coalesce(content,''))
                      @@ plainto_tsquery('english', :topic)
                LIMIT 3
            """),
            {"uid": user_id, "topic": topic},
        )
        insights = [row[0] for row in rows.fetchall() if row[0]]
        return " | ".join(insights[:3])
    except Exception:
        return ""


async def _log_meeting_insight(
    *, db: AsyncSession, user_id: str, topic: str, insight: str
) -> None:
    """Auto-log meeting insight into Vision Storehouse."""
    if not insight:
        return
    try:
        import uuid
        await db.execute(
            text("""
                INSERT INTO portfolio_entries (id, user_id, entry_type, title, content, is_public, created_at)
                VALUES (:id, :uid, 'meeting_insight', :title, :content, false, NOW())
            """),
            {
                "id": str(uuid.uuid4()),
                "uid": user_id,
                "title": f"Meeting Insight: {topic[:60]}",
                "content": insight,
            },
        )
        await db.commit()
    except Exception:
        pass
