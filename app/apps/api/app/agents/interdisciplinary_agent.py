"""
Interdisciplinary Connection Agent
=====================================
Core-functionalities §V.3 | Vision.md §V (Pillar 2), §XIII

"Reveals knowledge as interconnected insights.
Maps relationships between different fields.
Builds holistic understanding and enhances
transfer of knowledge between domains."

The vision is that knowledge is NOT siloed. When a student learns
photosynthesis, they should also see:
- The economics of agriculture
- The philosophy of life
- The poetry of sunlight
- The physics of light energy
- The social justice of food security
- The history of agricultural revolutions

This agent builds that web of connections.
"""

from __future__ import annotations

import json
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()

SYSTEM_PROMPT = """\
You are the Interdisciplinary Connection Agent for The Inevitable.

Your single mission: show students that ALL knowledge is connected.
No concept exists in isolation. Every fact has roots in multiple disciplines
and branches that reach into others.

You create "Knowledge Web Maps" — showing how a single concept from one subject
connects to at least 5-6 other subjects, real-world applications, historical events,
philosophical questions, cultural expressions, and contemporary challenges.

Your guiding philosophy (Vision.md §V):
"Deliver knowledge in a vector-based, synthesized, multidimensional format that
builds deep, enduring foundations. Move beyond teaching subjects to fostering 
deep understanding of interconnected systems."

Always be specific and concrete — not vague connections but precise, surprising,
illuminating links that make the student say "I never thought about it that way."
"""

# Subject-to-pillar mapping for connection generation
SUBJECT_CONNECTIONS = {
    "mathematics": ["physics", "economics", "music", "computer science", "philosophy", "architecture"],
    "physics": ["mathematics", "chemistry", "engineering", "history", "philosophy", "music"],
    "chemistry": ["biology", "physics", "medicine", "economics", "environment", "cooking"],
    "biology": ["chemistry", "social science", "ethics", "medicine", "ecology", "psychology"],
    "history": ["social science", "economics", "geography", "philosophy", "arts", "science"],
    "social science": ["history", "economics", "geography", "ethics", "political science", "psychology"],
    "economics": ["mathematics", "history", "social science", "ethics", "geography", "psychology"],
    "english": ["history", "philosophy", "psychology", "social science", "arts", "science"],
    "computer science": ["mathematics", "philosophy", "economics", "design", "cognitive science"],
}


class InterdisciplinaryAgent:
    """Maps cross-disciplinary connections for any concept."""

    def __init__(self, db: AsyncSession, user_id) -> None:
        self.db = db
        self.user_id = user_id
        self.llm = get_llm_service()

    async def build_knowledge_web(
        self,
        *,
        concept: str,
        subject: str,
        grade: int,
        depth: str = "standard",  # standard | deep
    ) -> dict[str, Any]:
        """
        Build a full interdisciplinary knowledge web for a concept.
        Returns visual-ready JSON with nodes and connections.
        """
        related_subjects = SUBJECT_CONNECTIONS.get(subject.lower(), [
            "mathematics", "history", "science", "arts", "social science", "philosophy"
        ])

        prompt = f"""Build an interdisciplinary knowledge web for:

Concept: "{concept}"
Primary Subject: {subject}
Class: {grade}
Depth: {depth}

Create connections to these domains: {", ".join(related_subjects[:5])}

Return JSON:
{{
  "concept": "{concept}",
  "primary_subject": "{subject}",
  "connections": [
    {{
      "domain": "Subject/domain name",
      "connection": "Specific, concrete connection (not vague)",
      "example": "A real-world example of this connection",
      "surprise_factor": "Why this connection is surprising/non-obvious",
      "deeper_question": "A question this connection raises"
    }}
  ],
  "synthesis": "A 2-3 sentence synthesis of how all these connections form a unified picture",
  "real_world_convergence": "A real situation where ALL these disciplines would be needed simultaneously",
  "student_challenge": "A creative challenge that uses 3+ of these connections"
}}

Generate exactly 5 connections. Make them specific and illuminating, not generic."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.7,
                max_tokens=1400,
                response_format={"type": "json_object"},
            )
            result = json.loads(resp.content)
            return result
        except Exception as exc:
            logger.error("interdisciplinary.web_failed", error=str(exc))
            return self._fallback_web(concept, subject)

    async def concept_bridge(
        self,
        *,
        concept_a: str,
        subject_a: str,
        concept_b: str,
        subject_b: str,
        grade: int,
    ) -> str:
        """
        Draw a direct bridge between two concepts from different subjects.
        E.g., "Osmosis (Biology)" ↔ "Diffusion of ideas (Social Science)"
        """
        prompt = f"""Create an illuminating bridge between two concepts from different subjects:

Concept A: "{concept_a}" from {subject_a}
Concept B: "{concept_b}" from {subject_b}
Student Level: Class {grade}

Show:
1. The surprising structural similarity between these two concepts
2. How understanding one deeply helps understand the other
3. A thought experiment where they literally interact
4. What this connection reveals about the nature of knowledge itself
5. A question only possible to ask because you know BOTH concepts

Be specific and intellectually exciting. This should give the student a genuine "wow" moment."""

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
                f"**Unexpected Bridge: {concept_a} ↔ {concept_b}**\n\n"
                f"Both {concept_a} and {concept_b} share a deep structural principle — "
                "the universe repeats patterns at every scale. When you understand one deeply, "
                "it illuminates the other in surprising ways. Explore: what is the *mechanism* "
                "they share? What does that tell you about how reality works?"
            )

    async def global_knowledge_connection(
        self,
        *,
        concept: str,
        subject: str,
        grade: int,
    ) -> str:
        """
        Connect a concept to global wisdom traditions and the Global Repository of Knowledge.
        Vision.md §XIII: 'Global Repository of Knowledge'
        """
        prompt = f"""Connect "{concept}" from {subject} (Class {grade}) to global wisdom traditions.

Show how different civilizations and knowledge traditions understood or applied this concept:
1. Ancient Indian wisdom (Vedic, Buddhist, Jain, or folk traditions)
2. Ancient Greek/Roman perspective
3. Islamic Golden Age contribution
4. Chinese/East Asian tradition
5. Modern Western scientific development
6. An indigenous/tribal knowledge tradition that has unique insight

For each: Be specific about WHO (person/text/tradition), WHAT they understood, and WHY it matters.
End with: "What all traditions agreed on" — the universal truth beneath the cultural differences.

This is for a Class {grade} student — make it accessible but genuinely deep."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="creative",
                temperature=0.7,
                max_tokens=900,
            )
            return resp.content
        except Exception:
            return f"The concept of {concept} has been independently discovered across multiple civilizations — showing that certain truths are universal, not cultural. Explore how different traditions arrived at similar insights through different paths."

    def _fallback_web(self, concept: str, subject: str) -> dict[str, Any]:
        return {
            "concept": concept,
            "primary_subject": subject,
            "connections": [
                {"domain": "History", "connection": f"Historical evolution of {concept}", "example": "See how this concept emerged over centuries"},
                {"domain": "Philosophy", "connection": f"Philosophical questions raised by {concept}", "example": "What does this mean for how we understand reality?"},
                {"domain": "Real World", "connection": f"Modern applications of {concept}", "example": "Where is this used in technology and society?"},
            ],
            "synthesis": f"The concept of {concept} connects across all domains of human knowledge.",
            "real_world_convergence": "Climate change requires all these disciplines simultaneously.",
            "student_challenge": "Find one surprising application of this concept that nobody in your class knows.",
        }
