"""
Metacognition Agent
=====================
Vision.md §LVIII: "How learning style impacts cognition.
Focus and attention as foundation of memory."
Core-functionalities §XLIV: Full metacognition spec.

This agent coaches students on HOW they learn — not just WHAT they learn:
- Identifies learning patterns and attention signatures
- Coaches on optimal study conditions (time of day, session length, break rhythms)
- Yoga & meditation integration for cognitive enhancement
- Provides metacognitive reports: "You learn mathematics best in 40-min blocks
  without phone. Your retention drops after 60 minutes."
- Guides students in building self-awareness about their own thinking process

Modes:
  session_analysis    — analyse a completed session for metacognitive signals
  learning_profile    — build a personal learning profile from history
  study_plan          — generate an optimised study plan based on metacognition
  mindfulness         — yoga/meditation guidance before study session
  reflection_coach    — guide end-of-session metacognitive reflection
"""

from __future__ import annotations

import json
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()


class MetacognitionAgent:
    """Coach students on HOW they learn, not just what they learn."""

    def __init__(self, db: AsyncSession, user_id) -> None:
        self.db = db
        self.user_id = user_id
        self.llm = get_llm_service()

    # ── System Prompt ────────────────────────────────────────────

    @property
    def system_prompt(self) -> str:
        return (
            "You are a Metacognition Coach — a specialist in the science of learning.\n"
            "Your role is to help students understand HOW they learn, not just WHAT they learn.\n\n"
            "You draw from:\n"
            "- Cognitive science (working memory, attention, retrieval practice, interleaving)\n"
            "- Indian wisdom (Yoga Nidra for memory, Pranayama for focus, Dharana for concentration)\n"
            "- Neuroscience (sleep and memory consolidation, spaced learning, the Feynman Technique)\n"
            "- Mindfulness research (how meditation improves working memory capacity)\n\n"
            "Always be warm, specific, actionable, and encouraging. "
            "Never lecturing — always coaching. Ask questions that make students discover insights themselves."
        )

    # ── Core Analysis ────────────────────────────────────────────

    async def analyse_session(
        self,
        *,
        session_duration_minutes: int,
        concepts_studied: list[str],
        confusion_events: int,
        messages_count: int,
        subject: str,
        grade: int,
    ) -> dict[str, Any]:
        """Analyse a completed learning session for metacognitive patterns."""

        prompt = f"""Analyse this learning session and provide metacognitive coaching:

Session Data:
- Duration: {session_duration_minutes} minutes
- Subject: {subject} (Class {grade})
- Concepts covered: {', '.join(concepts_studied[:10]) or 'not tracked'}
- Confusion events: {confusion_events}
- Total exchanges: {messages_count}

Return JSON:
{{
  "session_quality": "excellent|good|average|poor",
  "attention_pattern": "...",
  "optimal_session_length": "...",
  "key_insight": "One specific metacognitive insight for this student",
  "what_worked": ["..."],
  "what_to_improve": ["..."],
  "next_session_tip": "One concrete tip for the next session",
  "india_wisdom_tip": "A relevant Yoga/meditation/ancient wisdom technique",
  "study_rhythm_suggestion": "Best time of day and session structure for this student"
}}"""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.5,
                max_tokens=1200,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("metacognition.analyse_session_failed", error=str(exc))
            return self._fallback_session_analysis(session_duration_minutes, subject)

    async def build_learning_profile(
        self,
        *,
        grade: int,
        subjects: list[str],
        avg_session_minutes: float,
        total_sessions: int,
        mastered_concepts: list[str],
        struggled_concepts: list[str],
        pedagogy_preference: str,
    ) -> dict[str, Any]:
        """Build a comprehensive metacognitive learning profile for the student."""

        prompt = f"""Build a metacognitive learning profile:

Student Data:
- Grade: Class {grade}
- Subjects: {', '.join(subjects)}
- Average session length: {avg_session_minutes:.0f} minutes
- Total learning sessions: {total_sessions}
- Mastered concepts: {', '.join(mastered_concepts[:8])}
- Struggle areas: {', '.join(struggled_concepts[:8])}
- Preferred learning style: {pedagogy_preference}

Return JSON:
{{
  "learning_archetype": "Deep Diver|Quick Connector|Visual Thinker|Socratic Learner|etc",
  "cognitive_strengths": ["..."],
  "growth_areas": ["..."],
  "optimal_study_block_minutes": 40,
  "ideal_break_pattern": "...",
  "memory_encoding_style": "...",
  "recommended_techniques": [
    {{"technique": "...", "why_it_fits_you": "...", "how_to_start": "..."}}
  ],
  "india_practices": [
    {{"practice": "Trataka concentration technique", "benefit": "...", "duration": "5 min before study"}}
  ],
  "weekly_study_architecture": "...",
  "mindset_coaching": "A personalised 2-3 sentence coaching message"
}}"""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.6,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("metacognition.profile_failed", error=str(exc))
            return {"error": str(exc), "learning_archetype": "Explorer", "cognitive_strengths": []}

    async def mindfulness_session(
        self,
        *,
        duration_minutes: int = 5,
        mood: str = "neutral",
        upcoming_subject: str = "general",
    ) -> str:
        """
        Generate a personalised mindfulness/yoga session before studying.
        Draws from Pranayama, Dharana, and modern neuroscience.
        """
        prompt = f"""Create a {duration_minutes}-minute pre-study mindfulness session.

Student mood: {mood}
Upcoming subject: {upcoming_subject}

The session should:
1. Start with breath awareness (Pranayama)
2. Include Dharana (concentration) practice specific to {upcoming_subject}
3. End with a clear intention-setting for the study session

Format as clear step-by-step instructions. Warm, calm tone.
Include timing for each step. Draw from Yoga Nidra and ancient Indian concentration techniques."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt},
                ],
                task_type="creative",
                temperature=0.7,
                max_tokens=800,
            )
            return resp.content
        except Exception:
            return (
                f"**{duration_minutes}-Minute Pre-Study Centering**\n\n"
                "1. **Breath Awareness** (2 min): Sit comfortably. Inhale for 4 counts, hold for 4, exhale for 8. "
                "This activates the parasympathetic system — your brain's 'learning mode'.\n\n"
                "2. **Dharana** (2 min): Fix your gaze gently on one point. Let all other thoughts pass like clouds. "
                f"Visualise yourself understanding {upcoming_subject} with complete clarity.\n\n"
                "3. **Sankalpa** (1 min): State your intention: 'I will learn with full attention for the next session. "
                "Every concept I study today will become a permanent part of who I am.'"
            )

    async def reflection_debrief(
        self,
        *,
        session_summary: str,
        key_question: str,
    ) -> str:
        """End-of-session metacognitive reflection guide."""
        prompt = f"""Guide a metacognitive debrief for a student who just finished studying.

Session covered: {session_summary[:500]}
Student's key question/confusion: {key_question}

Create a 5-question guided reflection that:
1. Helps the student notice what learning felt like
2. Identifies where attention drifted
3. Connects new learning to existing knowledge
4. Builds confidence and curiosity for next session
5. Ends with a Feynman-style self-test

Be conversational and warm. No bullet lists. Flow like a wise mentor talking to the student."""

        try:
            resp = await self.llm.complete(
                messages=[{"role": "system", "content": self.system_prompt}, {"role": "user", "content": prompt}],
                task_type="conversation",
                temperature=0.7,
                max_tokens=700,
            )
            return resp.content
        except Exception:
            return (
                "Let's reflect on your session together:\n\n"
                "1. On a scale of 1-10, how present were you? When did your mind wander?\n"
                "2. Which moment felt like genuine 'aha'?\n"
                "3. If you had to teach what you just learned to a 10-year-old, what would you say?\n"
                "4. What one question is still alive in your mind?\n"
                "5. Name one thing you'll do differently next session based on today."
            )

    # ── Fallback ─────────────────────────────────────────────────

    def _fallback_session_analysis(self, duration: int, subject: str) -> dict[str, Any]:
        quality = "good" if duration >= 25 else "average"
        return {
            "session_quality": quality,
            "attention_pattern": f"{duration}-minute focused session",
            "optimal_session_length": "25-45 minutes with 5-minute breaks (Pomodoro)",
            "key_insight": "Short, focused sessions beat long unfocused marathons. Quality over quantity.",
            "what_worked": ["Completing the session", "Engaging with the material"],
            "what_to_improve": ["Try the Feynman technique: explain what you learned aloud after each concept"],
            "next_session_tip": f"Start tomorrow's {subject} session with a 2-minute recall test of today's concepts",
            "india_wisdom_tip": "Trataka (focused gazing): spend 3 minutes before studying looking at a candle flame. Ancient concentration technique backed by modern neuroscience.",
            "study_rhythm_suggestion": "Early morning (5-7 AM) or late evening (8-10 PM) are peak cognitive windows. Avoid studying immediately after meals.",
        }
