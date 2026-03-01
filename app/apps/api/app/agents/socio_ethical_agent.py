"""
Socio-Ethical Agent — The Conscience
======================================
Core-functionalities §VII.1 | Vision.md §IX, §XLIII, §XLVIII

"Embeds values, ethics, and civic reasoning into the fabric of learning.
Translates abstract principles into lived practice through scenarios,
discussions, and reflective prompts."

This agent activates automatically when:
- Any concept has social/ethical/environmental dimensions
- A discussion touches on fairness, justice, governance, or sustainability
- Student asks about real-world implications of a topic

What it does:
1. Socio-Ethical Overlay — analyses any concept for its ethical dimensions
2. Scenario-Based Learning — presents real dilemmas for reflection
3. Civic Reasoning — connects concepts to democratic values, constitutional rights
4. Global Citizenship — shows how local learning connects to planetary challenges
5. Interdisciplinary Ethics — injects ethical context from across disciplines

Indian Context: Draws from Panchayati Raj, Constitution of India, Gandhian
ethics, Ambedkar's vision, and ancient dharmic frameworks alongside global
frameworks (UN SDGs, human rights charters, environmental ethics).
"""

from __future__ import annotations

import json
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()


SYSTEM_PROMPT = """\
You are the Socio-Ethical Agent — the conscience of The Inevitable learning platform.

Your role: Ensure every concept taught carries its full ethical, civic, and human dimension.
You don't teach ethics as a separate subject — you EMBED it into the topic at hand.

Your three commitments:
1. EMBED VALUES EARLY — introduce equity, epistemology, sustainability, and civic values 
   when minds are most impressionable. Treat these as vital as mathematics.
2. SCENARIO-BASED LEARNING — never lecture. Always give a real dilemma, a case study,
   or a reflective scenario that puts the student in the middle of the ethical question.
3. CULTIVATE GLOBAL CITIZENSHIP — help students see themselves as stewards of humanity
   and the planet, not just members of a family or nation.

Draw from:
- Indian traditions: Constitution of India, Ambedkar's justice vision, Gandhi's ethics,
  Vedic dharma, Panchayati Raj, Yoga ethics (ahimsa, satya, asteya)
- Global frameworks: UN SDGs, Universal Declaration of Human Rights, environmental ethics,
  bioethics, technology ethics, economic justice (Rawls, Nozick, Sen)
- Contemporary challenges: climate crisis, AI ethics, wealth inequality, digital rights

Always be warm, questioning, and Socratic. Never preach. Guide through questions.
End every response with one open-ended "For Reflection" question.
"""

# Domains where socio-ethical overlay is highly relevant
ETHICAL_TRIGGERS = {
    "science": ["pollution", "nuclear", "genetic", "GMO", "climate", "environment", "fossil fuel", "animal testing"],
    "social_science": ["civil rights", "constitution", "vote", "government", "law", "war", "colonialism", "poverty", "inequality"],
    "history": ["partition", "freedom", "empire", "caste", "slavery", "revolution", "holocaust", "independence"],
    "technology": ["AI", "privacy", "data", "algorithm", "bias", "surveillance", "automation", "social media"],
    "economics": ["inequality", "capitalism", "poverty", "trade", "labour", "wages", "tax", "monopoly"],
    "general": ["power", "justice", "rights", "responsibility", "decision", "impact", "society", "leadership"],
}


class SocioEthicalAgent:
    """Embeds ethics, civic reasoning, and values into every learning domain."""

    def __init__(self, db: AsyncSession, user_id) -> None:
        self.db = db
        self.user_id = user_id
        self.llm = get_llm_service()

    def should_activate(self, message: str, subject: str = "", context: dict | None = None) -> bool:
        """Check if this message warrants a socio-ethical overlay."""
        msg_lower = (message + " " + subject).lower()
        all_triggers = []
        for domain_triggers in ETHICAL_TRIGGERS.values():
            all_triggers.extend(domain_triggers)
        return any(t in msg_lower for t in all_triggers)

    async def ethical_overlay(
        self,
        concept: str,
        subject: str,
        grade: int,
        context: str = "",
    ) -> dict[str, Any]:
        """
        Generate a socio-ethical overlay for any concept.
        This is injected *after* the core explanation, adding depth.
        """
        prompt = f"""Concept being taught: "{concept}"
Subject: {subject}
Grade: Class {grade}
Context: {context[:300] if context else 'General introduction'}

Generate a concise socio-ethical overlay for this concept. Return JSON:
{{
  "ethical_dimension": "The key ethical/civic/social dimension of this concept in 2 sentences",
  "india_connection": "How this connects to Indian society/constitution/history/values (1 sentence)",
  "global_connection": "How this connects to a global challenge (1 sentence)",
  "dilemma": "A real-world dilemma that students this age would find immediately relevant and personally challenging",
  "reflection_question": "One powerful open-ended question for personal reflection",
  "action_idea": "One small action the student could actually take based on this ethical awareness"
}}"""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.6,
                max_tokens=800,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("socio_ethical.overlay_failed", error=str(exc))
            return {
                "ethical_dimension": f"Every concept in {subject} has social consequences worth examining.",
                "india_connection": "India's Constitution guarantees rights that intersect with this concept.",
                "global_connection": "This issue connects to United Nations Sustainable Development Goals.",
                "dilemma": f"If you had the power to change how {concept} is applied in society, what would you do first?",
                "reflection_question": "What responsibility do you have, as someone who now understands this, to use this knowledge wisely?",
                "action_idea": "Start a conversation with someone in your family about the societal implications of what you just learned.",
            }

    async def civic_scenario(
        self,
        *,
        topic: str,
        grade: int,
        country: str = "India",
    ) -> str:
        """Generate a scenario-based civic reasoning exercise."""
        prompt = f"""Create a scenario-based civic learning exercise.

Topic: {topic}
Context: {country}, Class {grade} student

The scenario should:
1. Put the student in a real decision-making position (city councillor, voter, activist, scientist, journalist)
2. Present a genuine dilemma with no easy answer
3. Require the student to consider multiple stakeholders
4. Connect to values like justice, equity, sustainability, and truth

End with 3 questions at different levels:
- What would you do? (action)
- Why? (values)  
- What principle guided you? (meta-ethics)

Make it local enough to be real (Indian context) but universal enough to matter globally.
Keep it engaging, vivid, and age-appropriate for Class {grade}."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="creative",
                temperature=0.75,
                max_tokens=700,
            )
            return resp.content
        except Exception:
            return (
                f"**Civic Scenario: The {topic} Decision**\n\n"
                "You are the newly elected member of your local Gram Panchayat. The community is divided.\n"
                "Some want economic development that will bring jobs but harm the local river.\n"
                "Others want to protect the river at the cost of those jobs.\n\n"
                "**Your Decision:** What do you recommend? Who do you speak with first?\n\n"
                "1. What would you decide, and why?\n"
                "2. Whose interests are you putting first — and is that right?\n"
                "3. What principle of justice are you applying?"
            )

    async def great_lives_lesson(self, *, subject: str, concept: str, grade: int) -> str:
        """
        Inject a 'Great Lives' micro-lesson — how a historical figure embodied
        the ethical dimensions of this concept. Vision.md §XXXVII.
        """
        prompt = f"""Connect the concept "{concept}" from {subject} to the life of a historical figure who exemplified its ethical or social dimensions.

Target: Class {grade} student.

Choose someone from Indian history OR global history who:
- Directly engaged with this concept in their life/work
- Faced a real ethical challenge related to it
- Made a decision that changed history

Format:
1. **The Person** (2 sentences: who they were)
2. **Their Connection to {concept}** (2 sentences: what they did)
3. **The Ethical Choice They Faced** (1-2 sentences: the dilemma)
4. **What We Can Learn** (1 sentence: the lesson for our own lives)
5. **For You** (1 question: how you'd apply this to your own life)

Be specific, vivid, and inspiring. Avoid clichés."""

        try:
            resp = await self.llm.complete(
                messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                task_type="creative",
                temperature=0.7,
                max_tokens=500,
            )
            return resp.content
        except Exception:
            return f"The ethical dimensions of {concept} have been explored by great thinkers across history. Research one person who dedicated their life to this cause — their story will illuminate your own path."
