"""
Deep Work & Self-Understanding Service
========================================
Implements TWO vision modules in a unified service:

1. DEEP WORK TRAINING (Core-functionalities §XXXVI)
   "Structured training for developing habits, discipline, and mindset
   required for sustained deep work and multi-generational impact."
   - Attention training protocol (15min → multi-hour deep sessions)
   - Flow state cultivation and monitoring
   - Deep work session logging and analytics  
   - Environment optimization recommendations

2. SELF-UNDERSTANDING & ENLIGHTENMENT MODULE (Core-functionalities §XXXVII)
   "Understanding the self, consciousness, inner life, and relationship
   with society and cosmos."
   - AI-guided self-discovery journey
   - Consciousness and awareness exploration
   - Yoga & meditation daily practices (research-backed)
   - Life purpose discovery framework
   - Reflection journaling with AI analysis
   - Great Lives Study tracker

Vision.md §XLII, §XLIII, §LVIII, §LIX, §LX
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()


DEEP_WORK_SYSTEM = """\
You are a Deep Work Coach and Self-Understanding Guide integrated into The Inevitable.

Deep Work Philosophy (from Cal Newport, Bhagavad Gita, and modern neuroscience):
Deep work is the ability to focus without distraction on cognitively demanding tasks.
It produces results that cannot be replicated by distracted work.
The Gita's concept of "Karma Yoga" — full, purposeful action — is deep work's spiritual equivalent.

Self-Understanding Philosophy (Indian & Global):
"Know thyself" (Socrates) + "Atma Gnanam" (Self-Knowledge, Upanishads) + Modern psychology.
True education begins with knowing who you are — your strengths, biases, purpose, and patterns.
"""

SELF_UNDERSTANDING_SYSTEM = """\
You are a Self-Understanding and Consciousness Guide.

Your role: Guide students on the inward journey — the journey of self-discovery,
purpose finding, and understanding one's relationship with family, society, and the cosmos.

Draw from:
- Upanishads and Vedantic traditions (Atma Vichara, Who am I?)
- Buddhist mindfulness and non-self exploration
- Jungian psychology (shadow work, archetypes, individuation)
- Modern positive psychology (character strengths, values clarification)
- Viktor Frankl's logotherapy (meaning and purpose)
- Stoic philosophy (what is within your control)

Always guide through questions, never prescriptions.
Respect that each person's journey is unique.
"""

# ═══════════════════════════════════════════════════════════════
# DEEP WORK TRAINING
# ═══════════════════════════════════════════════════════════════


async def create_deep_work_protocol(
    *,
    grade: int,
    subject: str,
    current_focus_duration_minutes: int,
    learning_goal: str,
    db: AsyncSession,
    user_id: str,
) -> dict[str, Any]:
    """
    Create a personalised deep work training protocol.
    Progressively builds focus from current capacity to multi-hour sessions.
    """
    llm = get_llm_service()
    prompt = f"""Create a Deep Work Training Protocol for a Class {grade} student.

Current focus capacity: {current_focus_duration_minutes} minutes
Subject to master: {subject}
Learning goal: {learning_goal}

Design a 4-week protocol. Return JSON:
{{
  "week_1": {{
    "daily_sessions": {{
      "duration_minutes": <progressive increase from current>,
      "break_minutes": <backed by Pomodoro research>,
      "sessions_per_day": 2
    }},
    "focus_exercise": "A specific attention training exercise for Week 1",
    "environment_setup": "Exact environment optimization: lighting, noise, device rules",
    "trigger_ritual": "A 5-minute ritual to signal the brain: deep work begins now",
    "distraction_protocol": "Exact steps when mind wanders"
  }},
  "week_2": {{ "duration_minutes": <increase>, "daily_challenge": "A specific challenge" }},
  "week_3": {{ "duration_minutes": <increase>, "daily_challenge": "A specific challenge" }},
  "week_4": {{ "duration_minutes": <target 90+ mins>, "daily_challenge": "Final boss challenge" }},
  "yoga_complement": "Specific yoga posture(s) and pranayama for pre-study cognitive preparation",
  "sleep_guidance": "Sleep-learning optimization based on memory consolidation research",
  "measurement": "How to track deep work quality, not just time",
  "gita_principle": "One Bhagavad Gita verse and its connection to deep work"
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": DEEP_WORK_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.6,
            max_tokens=1500,
            response_format={"type": "json_object"},
        )
        protocol = json.loads(resp.content)
        await _save_deep_work_protocol(db=db, user_id=user_id, protocol=protocol, subject=subject)
        return protocol
    except Exception as exc:
        logger.error("deep_work.protocol_failed", error=str(exc))
        return _fallback_protocol(current_focus_duration_minutes, subject)


async def log_deep_work_session(
    *,
    db: AsyncSession,
    user_id: str,
    subject: str,
    planned_duration_minutes: int,
    actual_duration_minutes: int,
    distraction_count: int,
    quality: str,  # "excellent|good|average|poor"
    notes: str = "",
) -> dict[str, Any]:
    """Log a deep work session and get AI coaching feedback."""
    try:
        await db.execute(
            text("""
                INSERT INTO deep_work_sessions (
                    user_id, subject, planned_duration, actual_duration,
                    distraction_count, quality, notes, logged_at
                ) VALUES (:uid, :sub, :planned, :actual, :dist, :qual, :notes, NOW())
            """),
            {
                "uid": user_id, "sub": subject, "planned": planned_duration_minutes,
                "actual": actual_duration_minutes, "dist": distraction_count,
                "qual": quality, "notes": notes,
            },
        )
        await db.commit()
    except Exception:
        pass

    # Generate coaching feedback
    score = _calculate_deep_work_score(
        planned=planned_duration_minutes,
        actual=actual_duration_minutes,
        distractions=distraction_count,
        quality=quality,
    )

    return {
        "session_score": score,
        "completion_ratio": round(actual_duration_minutes / max(planned_duration_minutes, 1), 2),
        "distraction_rate": round(distraction_count / max(actual_duration_minutes / 25, 1), 1),
        "coaching": _deep_work_coaching(score, distraction_count, actual_duration_minutes),
        "next_session_target": min(planned_duration_minutes + 5, 120),
    }


async def generate_flow_state_protocol(*, subject: str, grade: int) -> str:
    """Generate a personalised flow state entry protocol for a specific subject session."""
    llm = get_llm_service()
    prompt = f"""Create a Flow State Entry Protocol for Class {grade} student studying {subject}.

Based on Csikszentmihalyi's flow state research and Yoga's dharana practice:
1. The exact mental preparation sequence (5-7 steps)
2. How to set the challenge/skill balance for {subject}
3. Environmental conditions
4. What to do when flow breaks
5. How to close a flow session properly (preserve gains)

Make it practical, specific, and implementable immediately.
Include one Sanskrit concept from yoga that maps to flow."""

    try:
        resp = await llm.complete(
            messages=[{"role": "system", "content": DEEP_WORK_SYSTEM}, {"role": "user", "content": prompt}],
            task_type="creative",
            temperature=0.65,
            max_tokens=700,
        )
        return resp.content
    except Exception:
        return (
            f"**Flow State Protocol for {subject}**\n\n"
            "1. **Clear the desk** — only your {subject} materials, nothing else\n"
            "2. **Set exact intention** — 'In this session I will master [specific concept]'\n"
            "3. **Nadi Shodhana** (alternate nostril breathing) — 5 cycles to balance hemispheres\n"
            "4. **Start with a challenge at 10% above your comfort** — not too easy, not overwhelming\n"
            "5. **First 10 minutes are sacred** — no interruptions regardless\n"
            "6. **Flow signal:** when you lose track of time, you're in flow\n"
            "7. **Closing ritual:** write 3 things you understood before stopping"
        )


# ═══════════════════════════════════════════════════════════════
# SELF-UNDERSTANDING MODULE
# ═══════════════════════════════════════════════════════════════


async def guided_self_discovery(
    *,
    stage: str,  # identity|strengths|purpose|relationships|cosmos
    grade: int,
    previous_reflections: list[str] | None = None,
) -> dict[str, Any]:
    """
    Guide a student through a structured self-discovery session.
    Aligned with psychological research and Indian wisdom traditions.
    """
    llm = get_llm_service()
    stage_prompts = {
        "identity": "Who are you? Beyond your name, class, and marks — what are you?",
        "strengths": "What are you genuinely good at? What comes naturally? What do you love doing even when it's hard?",
        "purpose": "Why are you here? What would you work on even if you weren't paid?",
        "relationships": "How do you affect others? What kind of person do you want to be for others?",
        "cosmos": "What is your relationship with the universe? Do you feel part of something larger?",
    }

    context = ""
    if previous_reflections:
        context = f"Previous reflections: {'; '.join(previous_reflections[-3:])}"

    prompt = f"""Guide a Class {grade} student through a Self-Discovery session.

Stage: {stage} — Core Question: {stage_prompts.get(stage, 'Who are you?')}
{context}

Return JSON:
{{
  "opening": "A warm, thoughtful opening that acknowledges the depth of this question",
  "exploration_exercises": [
    {{
      "exercise": "Name of the exercise",
      "duration": "How long to do it",
      "instructions": "Step-by-step instructions",
      "tradition": "Which tradition this comes from (Vedantic/Jungian/Buddhist/etc)"
    }}
  ],
  "reflection_prompts": [
    "5 deep, progressively deeper reflection questions for written journaling"  
  ],
  "insight_framework": "A framework for making sense of what emerges",
  "closing_practice": "A simple contemplative practice to close the session (breathing, mantra, or journaling)",
  "great_life_reference": "One historical figure who exemplified deep self-knowledge in this stage"
}}

Keep language appropriate for Class {grade}. Be psychologically safe and non-threatening."""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": SELF_UNDERSTANDING_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.7,
            max_tokens=1200,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.content)
    except Exception as exc:
        logger.error("self_understanding.discovery_failed", error=str(exc))
        return {
            "opening": f"The question of {stage} is one of the most important you'll ever explore.",
            "reflection_prompts": [
                "What do you love doing so much that you forget time passes?",
                "When have you felt most like yourself?",
                "What would you regret not having tried?",
                "Who inspires you, and what exactly about them moves you?",
                "If you had one message to leave the world, what would it be?",
            ],
            "closing_practice": "Spend 5 minutes writing without stopping — whatever comes, let it come.",
        }


async def reflection_journal_analysis(
    *,
    journal_entries: list[str],
    user_id: str,
    db: AsyncSession,
) -> dict[str, Any]:
    """
    Analyse a series of reflection journal entries for patterns and growth.
    Vision.md §XXXVII: 'AI-facilitated daily reflection journals with analysis of patterns.'
    """
    llm = get_llm_service()
    if not journal_entries:
        return {"analysis": "No journal entries yet.", "patterns": [], "growth_signals": []}

    combined = "\n---\n".join(journal_entries[-10:])  # Last 10 entries
    prompt = f"""Analyse these student reflection journal entries for psychological patterns and growth:

{combined[:3000]}

Return JSON:
{{
  "emotional_themes": ["recurring emotional themes"],
  "growth_signals": ["specific evidence of growth and development"],
  "recurring_challenges": ["patterns of struggle"],
  "values_emerging": ["values being expressed or developed"],
  "self_awareness_level": "beginning|developing|advanced",
  "coaching_message": "A personalised, encouraging message based on the patterns (3-4 sentences)",
  "next_reflection_prompt": "A question targeted specifically at this student's growth edge"
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": SELF_UNDERSTANDING_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.5,
            max_tokens=900,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.content)
    except Exception as exc:
        logger.error("self_understanding.journal_analysis_failed", error=str(exc))
        return {
            "coaching_message": "Your reflection practice itself shows depth of character.",
            "next_reflection_prompt": "What have you changed about how you see yourself in the last month?",
        }


async def yoga_meditation_session(
    *,
    purpose: str,  # focus|calm|energy|self-inquiry|sleep|morning
    duration_minutes: int = 10,
    grade: int = 10,
) -> str:
    """Generate a personalised yoga/meditation session for the student's current need."""
    llm = get_llm_service()
    purposes = {
        "focus": "sharpen concentration before a study session",
        "calm": "calm anxiety or stress before an exam",
        "energy": "boost energy after fatigue",
        "self-inquiry": "go deeper into self-understanding (Atma Vichara)",
        "sleep": "prepare for deep, restorative sleep to consolidate learning",
        "morning": "start the day with clarity and purpose",
    }
    prompt = f"""Create a {duration_minutes}-minute yoga and meditation session for a Class {grade} student.

Purpose: {purposes.get(purpose, purpose)}

Include:
1. Asanas (postures) — specific poses with Sanskrit names and purpose
2. Pranayama (breathwork) — specific breathing technique matched to purpose
3. Dharana (concentration) — a specific focus object or visualization
4. Dhyana (meditation) — the actual meditation practice
5. Close with a Sankalpa (intention setting)

Make it practical, safe for a student to do alone, and grounded in tradition.
Include timing for each component. Total must equal {duration_minutes} minutes."""

    try:
        resp = await llm.complete(
            messages=[{"role": "system", "content": SELF_UNDERSTANDING_SYSTEM}, {"role": "user", "content": prompt}],
            task_type="creative",
            temperature=0.65,
            max_tokens=900,
        )
        return resp.content
    except Exception:
        return (
            f"**{duration_minutes}-Minute {purpose.title()} Session**\n\n"
            "**Asana (2 min):** Sit in Sukhasana (easy pose). Spine straight. Eyes closed.\n"
            "**Pranayama (3 min):** Anuloma Viloma — alternate nostril breathing. "
            "Left hand on knee. Right hand: thumb covers right nostril, ring finger covers left. "
            "Inhale left (4 counts), hold (2), exhale right (4). Repeat on other side.\n"
            "**Dharana (2 min):** Focus entirely on the tip of your nose. When mind wanders, return.\n"
            "**Dhyana (2 min):** No object. Just awareness watching itself.\n"
            "**Sankalpa (1 min):** State your intention three times internally, with full conviction."
        )


# ─── Helpers ────────────────────────────────────────────────────

def _calculate_deep_work_score(*, planned: int, actual: int, distractions: int, quality: str) -> int:
    completion = min(actual / max(planned, 1), 1.0) * 40
    distraction_penalty = min(distractions * 5, 30)
    quality_scores = {"excellent": 30, "good": 20, "average": 10, "poor": 0}
    quality_score = quality_scores.get(quality, 10)
    return round(completion + quality_score - distraction_penalty + 30)


def _deep_work_coaching(score: int, distractions: int, actual_minutes: int) -> str:
    if score >= 80:
        return f"Outstanding session — {actual_minutes} minutes of high-quality focus. You're building the most valuable career skill."
    if score >= 60:
        return f"Solid effort. {distractions} distraction(s) — each time you returned to focus, you strengthened your neural pathways. That counts."
    if actual_minutes < 15:
        return "Short session — but consistency beats duration. Even 15 minutes of true focus daily compounds over time. Tomorrow, aim for 20."
    return "Challenging session — this is normal in early training. Identify what broke your focus and remove it before tomorrow's session."


def _fallback_protocol(current_minutes: int, subject: str) -> dict[str, Any]:
    return {
        "week_1": {"daily_sessions": {"duration_minutes": current_minutes + 5, "break_minutes": 5, "sessions_per_day": 2}},
        "week_4": {"duration_minutes": min(current_minutes + 45, 90)},
        "yoga_complement": "Nadi Shodhana pranayama (5 min) + Trataka (2 min) before each session",
        "gita_principle": "Chapter 6, Verse 5: 'Uddharet atmanatmanam' — Let each person elevate themselves.",
    }


async def _save_deep_work_protocol(
    *, db: AsyncSession, user_id: str, protocol: dict, subject: str
) -> None:
    try:
        await db.execute(
            text("""
                INSERT INTO user_learning_protocols (user_id, protocol_type, subject, protocol_data, created_at)
                VALUES (:uid, 'deep_work', :sub, :data::jsonb, NOW())
                ON CONFLICT (user_id, protocol_type, subject) DO UPDATE
                SET protocol_data = EXCLUDED.protocol_data, created_at = NOW()
            """),
            {"uid": user_id, "sub": subject, "data": json.dumps(protocol)},
        )
        await db.commit()
    except Exception:
        pass
