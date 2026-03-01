"""
Reflection-Relation-Realization (RRR) Assessment Engine
=========================================================
From Vision.md §XXXVIII: "Tests of Reflection, not Memory.
Every act of learning should lead to REFLECTION → RELATION → REALIZATION."

This service generates RRR-type assessments that measure MEANING not memorization:
  - Reflection: Why does this matter? What do I feel/notice?
  - Relation: How does this connect to real life, my community, other concepts?
  - Realization: What has changed in how I see the world? What will I do differently?

Also includes a daily/weekly reflection journal system.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.state import AgentState
from app.services.dsp_service import build_sub_agent_prompt
from app.services.llm_service import get_llm_service

logger = structlog.get_logger()


# ── RRR Assessment Generator ───────────────────────────────────────


async def generate_rrr_assessment(
    *,
    concept: str,
    subject: str,
    grade: int,
    real_world_context: str | None = None,
    student_context: str | None = None,
    num_questions: int = 5,
) -> dict[str, Any]:
    """
    Generate a Reflection-Relation-Realization assessment for a concept.

    Returns a structured dict with:
    - reflection_questions: introspective/metacognitive
    - relation_questions: connecting to life/society/other concepts
    - realization_challenges: action/change prompts
    - scoring_rubric: how to evaluate (for educators)
    """
    llm = get_llm_service()

    system_prompt = (
        "You are an educational assessment designer specialising in the "
        "Reflection-Relation-Realization (RRR) framework. You create assessments "
        "that measure MEANING and WISDOM, not memorization. "
        "Your questions always:\n"
        "1. REFLECT: Ask students to question, wonder, and notice\n"
        "2. RELATE: Connect the concept to their personal life, community, India, world\n"
        "3. REALIZE: Challenge them to act, change, or commit to something differently\n"
        "Never ask factual recall questions. Never ask 'What is X?' — always ask 'Why does X matter?'"
    )

    context_lines = [
        f"Concept: {concept}",
        f"Subject: {subject}",
        f"Grade: Class {grade} (CBSE/India context)",
    ]
    if real_world_context:
        context_lines.append(f"Real-World Frame: {real_world_context}")
    if student_context:
        context_lines.append(f"Student Background: {student_context}")

    prompt = f"""Generate a RRR assessment for:
{chr(10).join(context_lines)}

Return STRICTLY valid JSON:
{{
  "concept": "...",
  "reflection_questions": [
    {{"question": "...", "type": "reflection", "guide": "what to look for in a good answer"}}
    // 2-3 questions
  ],
  "relation_questions": [
    {{"question": "...", "type": "relation", "local_context": "India/community hook"}}
    // 2-3 questions
  ],
  "realization_challenges": [
    {{"challenge": "...", "action_type": "personal|social|creative", "timeframe": "today|this week|this month"}}
    // 1-2 challenges
  ],
  "scoring_rubric": {{
    "excellent": "...",
    "good": "...",
    "developing": "..."
  }},
  "educator_note": "..."
}}"""

    try:
        response = await llm.complete(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.7,
            max_tokens=2048,
            response_format={"type": "json_object"},
        )
        import json
        result = json.loads(response.content)
        result["_metadata"] = {
            "framework": "RRR",
            "concept": concept,
            "grade": grade,
            "generated_at": __import__("datetime").datetime.utcnow().isoformat(),
        }
        return result
    except Exception as exc:
        logger.error("rrr.generation_failed", error=str(exc))
        return _fallback_rrr(concept, subject, grade)


def _fallback_rrr(concept: str, subject: str, grade: int) -> dict[str, Any]:
    """Fallback when LLM fails."""
    return {
        "concept": concept,
        "reflection_questions": [
            {"question": f"How did learning about {concept} make you feel? Did it surprise you?", "type": "reflection", "guide": "Look for emotional engagement and genuine curiosity"},
            {"question": f"What is the most important thing you noticed about {concept} that others might miss?", "type": "reflection", "guide": "Depth of observation"},
        ],
        "relation_questions": [
            {"question": f"Where do you see {concept} at work in your neighbourhood or city?", "type": "relation", "local_context": "India/community"},
            {"question": f"How might understanding {concept} help you or someone you care about?", "type": "relation", "local_context": "Personal impact"},
        ],
        "realization_challenges": [
            {"challenge": f"Write one concrete action you'll take this week because of what you learned about {concept}", "action_type": "personal", "timeframe": "this week"},
        ],
        "scoring_rubric": {
            "excellent": "Student demonstrates genuine reflection, draws novel connections, commits to action",
            "good": "Student engages meaningfully but connections are surface-level",
            "developing": "Student stays at factual level — encourage deeper wondering",
        },
        "educator_note": f"Focus on genuine engagement, not right answers, for {concept} in {subject}.",
        "_metadata": {"framework": "RRR", "concept": concept, "grade": grade, "fallback": True},
    }


# ── Reflection Journal ─────────────────────────────────────────────


async def generate_daily_reflection_prompt(
    *,
    concepts_covered_today: list[str],
    subject: str,
    grade: int,
    student_name: str | None = None,
) -> dict[str, Any]:
    """
    Generate a daily reflection journal prompt based on today's learning.

    These are open-ended prompts the student answers at end of day.
    """
    llm = get_llm_service()

    concepts_str = ", ".join(concepts_covered_today) if concepts_covered_today else subject

    prompt = f"""Generate a daily reflection journal prompt for a Class {grade} student 
who studied: {concepts_str} ({subject}) today.

The prompt should:
1. Be warm, personal, and non-judgmental
2. Ask the student to connect today's learning to their real life (India context)
3. Include one "wonder" question (something to ponder before sleeping)
4. Include one "gratitude" nudge (something they're glad they learned)

Return JSON:
{{
  "opening": "A warm 1-sentence greeting personalized to today",
  "main_prompt": "The core reflection question (2-3 sentences)",
  "wonder_question": "Something to ponder overnight",
  "gratitude_nudge": "Complete this: Today I'm glad I learned... because...",
  "tomorrow_intention": "One intention for tomorrow's learning"
}}"""

    try:
        response = await llm.complete(
            messages=[{"role": "user", "content": prompt}],
            task_type="creative",
            temperature=0.8,
            max_tokens=600,
            response_format={"type": "json_object"},
        )
        import json
        return json.loads(response.content)
    except Exception:
        concept = concepts_covered_today[0] if concepts_covered_today else subject
        return {
            "opening": "Let's take a moment to reflect on your day of learning.",
            "main_prompt": f"You explored {concept} today. Where in your life does this show up? How does knowing this change anything for you?",
            "wonder_question": f"If {concept} didn't exist, what would be different about the world tonight?",
            "gratitude_nudge": f"Today I'm glad I learned about {concept} because...",
            "tomorrow_intention": "Tomorrow I want to explore one question that came up today but I didn't get to ask.",
        }


# ── Cognitive Signal Detector ──────────────────────────────────────


def detect_cognitive_signals(messages: list[dict[str, str]]) -> dict[str, Any]:
    """
    Analyse conversation history to detect cognitive signals.
    Used by supervisor to trigger live DSP adaptation.

    Returns:
    {
      "confusion": bool,
      "disengagement": bool,
      "frustration": bool,
      "mastery_achieved": bool,
      "engagement_level": "high|medium|low",
      "recommended_dsp_adjustment": str | None
    }
    """
    confusion_markers = ["i don't understand", "confused", "what does", "i'm lost", "don't get it", "unclear", "huh?", "what?"]
    frustration_markers = ["this is hard", "too difficult", "can't do this", "hate this", "boring", "useless", "why am i learning this"]
    disengagement_markers = ["ok", "k", "sure", "whatever", "fine", "yes", "no"]  # Very short replies
    mastery_markers = ["i understand", "i get it", "makes sense", "now i see", "oh!", "exactly", "that's clear"]

    if not messages:
        return {"confusion": False, "disengagement": False, "frustration": False, "mastery_achieved": False, "engagement_level": "medium", "recommended_dsp_adjustment": None}

    # Look at last 4 student messages
    student_msgs = [m["content"].lower().strip() for m in messages if m.get("role") == "user"][-4:]

    confusion_count = sum(
        1 for msg in student_msgs
        if any(marker in msg for marker in confusion_markers)
    )
    frustration_count = sum(
        1 for msg in student_msgs
        if any(marker in msg for marker in frustration_markers)
    )
    short_replies = sum(1 for msg in student_msgs if len(msg.split()) <= 3)
    mastery_count = sum(
        1 for msg in student_msgs
        if any(marker in msg for marker in mastery_markers)
    )

    confusion = confusion_count >= 1
    frustration = frustration_count >= 1
    disengagement = short_replies >= 3

    engagement_level = "high"
    if disengagement or frustration:
        engagement_level = "low"
    elif confusion:
        engagement_level = "medium"

    # Determine recommended DSP adjustment
    adjustment = None
    if frustration:
        adjustment = "switch_to_analogy"  # Use AnalogyAgent + simpler tone
    elif confusion and confusion_count >= 2:
        adjustment = "switch_to_socratic"  # Guided questioning to build from scratch
    elif disengagement:
        adjustment = "inject_gamification"  # Add challenge/reward framing
    elif mastery_count >= 2:
        adjustment = "advance_complexity"  # Increase density, add connections

    return {
        "confusion": confusion,
        "confusion_count": confusion_count,
        "disengagement": disengagement,
        "frustration": frustration,
        "mastery_achieved": mastery_count >= 2,
        "engagement_level": engagement_level,
        "recommended_dsp_adjustment": adjustment,
        "signal_strength": max(confusion_count, frustration_count, short_replies),
    }
