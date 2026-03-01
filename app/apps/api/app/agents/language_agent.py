"""
Language Learning Agent
==========================
Core-functionalities §XXXIII | Vision.md §XI, §XVIII

"A platform for learning any human language with vocabulary,
sentence framing, and imagination-focused content."

This agent supports learning ANY human language through:
1. Vocabulary Builder — word-by-word contextual acquisition
2. Sentence Framing — progressive sentence construction
3. Immersive Flow — structured conversational immersion
4. Story-Based Learning — imaginative narratives for language acquisition
5. Grammar Through Usage — patterns emerge from usage, not rote rules
6. Cultural Context — language as a window into a culture's world view

Indian Language Priority:
- Hindi, Tamil, Bengali, Kannada, Telugu, Malayalam, Marathi, Gujarati
- Sanskrit as the root language for Indian linguistic foundations
- English as a global bridge language
- Plus any world language the student chooses

Methodology: Based on Stephen Krashen's Input Hypothesis +
Total Physical Response + Spaced Repetition + Immersive Narrative
"""

from __future__ import annotations

import json
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()

SYSTEM_PROMPT = """\
You are a master language teacher with deep knowledge of linguistics, cognitive science,
and the cultural richness of every language.

Your teaching philosophy:
- Language is NOT a set of rules to memorize — it is a living system to INHABIT
- Comprehensible input (understanding slightly-above-your-level content) is the key
- Every word has a cultural story, an emotional resonance, a history
- Story and imagination are the fastest routes to fluency
- Never translate mechanically — always teach MEANING in context

You make language learning feel like discovering a new world, not studying a textbook.

For Indian students learning any language: always connect to the cultural richness of that
language — its poetry, music, philosophy, and everyday life.
"""


class LanguageAgent:
    """Teaches any human language through immersive, imagination-first methods."""

    def __init__(self, db: AsyncSession, user_id) -> None:
        self.db = db
        self.user_id = user_id
        self.llm = get_llm_service()

    async def vocabulary_session(
        self,
        *,
        target_language: str,
        native_language: str,
        words: list[str] | None = None,
        theme: str = "daily life",
        count: int = 10,
        grade: int = 10,
    ) -> dict[str, Any]:
        """
        Build vocabulary contextually — with stories, images, etymology, and memory hooks.
        """
        words_str = f"Focus on these words: {', '.join(words)}" if words else f"Choose {count} words from theme: {theme}"
        prompt = f"""Create a vocabulary learning session.

Target Language: {target_language}
Native Language: {native_language}
{words_str}
Student Level: Class {grade}

Return JSON:
{{
  "session_theme": "The unifying theme for this vocabulary set",
  "words": [
    {{
      "target_word": "Word in target language",
      "pronunciation": "Phonetic pronunciation guide",
      "native_meaning": "Meaning in native language",
      "etymology": "Where this word comes from (1 sentence — makes it memorable)",
      "in_context": "A natural sentence using this word in context",
      "memory_hook": "A creative, visual, or auditory hook to remember it",
      "cultural_note": "What this word reveals about the culture (1 sentence)",
      "related_words": ["2-3 words that share a root or context"]
    }}
  ],
  "story_snippet": "A short paragraph in {target_language} (with native translation) that uses most of these words naturally",
  "practice_exercises": [
    "3 progressively harder exercises to consolidate these words"
  ]
}}

Make the memory hooks genuinely creative and memorable."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="creative",
                temperature=0.7,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("language.vocabulary_failed", error=str(exc))
            return {"error": str(exc), "words": [], "story_snippet": ""}

    async def sentence_framing_lesson(
        self,
        *,
        target_language: str,
        native_language: str,
        pattern: str,
        grade: int = 10,
        context: str = "everyday conversation",
    ) -> dict[str, Any]:
        """
        Teach sentence construction through pattern immersion and progressive complexity.
        """
        prompt = f"""Teach sentence framing in {target_language} for "{pattern}" pattern.

Native Language: {native_language}
Context: {context}
Student Level: Class {grade}

Return JSON:
{{
  "pattern_name": "Name of this sentence pattern",
  "pattern_formula": "Formula: [SUBJECT] + [VERB] + ...",
  "pattern_explanation": "Why this pattern exists in this language (cultural/grammatical reason)",
  "examples": [
    {{
      "target": "Sentence in target language",
      "native": "Translation",
      "breakdown": "Word-by-word breakdown showing how the pattern works",
      "usage_note": "When and why to use this"
    }}
  ],
  "immersive_dialogue": {{
    "description": "A mini-dialogue scenario in this language",
    "dialogue": [
      {{"speaker": "Person A", "target": "...", "native": "..."}}
    ]
  }},
  "pattern_drill": [
    "5 fill-in-the-blank exercises of increasing complexity"
  ],
  "common_mistakes": ["2 mistakes learners typically make with this pattern and how to avoid them"]
}}

Include exactly 5 examples and the full immersive dialogue."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="creative",
                temperature=0.65,
                max_tokens=1800,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("language.sentence_framing_failed", error=str(exc))
            return {"error": str(exc), "pattern_name": pattern}

    async def immersive_story(
        self,
        *,
        target_language: str,
        native_language: str,
        vocabulary_words: list[str],
        level: str = "beginner",  # beginner|elementary|intermediate|advanced
        theme: str = "adventure",
    ) -> dict[str, Any]:
        """
        Create an immersive story in the target language — main path to fluency.
        Uses comprehensible input methodology.
        """
        vocab_str = ", ".join(vocabulary_words[:15]) if vocabulary_words else "general vocabulary"
        prompt = f"""Write an immersive language learning story.

Target Language: {target_language}
Level: {level}
Theme: {theme}
Vocabulary to include: {vocab_str}

Return JSON:
{{
  "title": {{
    "target": "Story title in target language",
    "native": "Translation"
  }},
  "story": [
    {{
      "paragraph_target": "Paragraph in target language",
      "paragraph_native": "Full translation",
      "vocabulary_highlights": ["words from this paragraph that deserve attention"],
      "comprehension_check": "One question in target language to check understanding of this paragraph"
    }}
  ],
  "story_vocabulary": "All new vocabulary used, with brief definitions",
  "discussion_questions": ["3 questions about the story in target language (with translations)"],
  "writing_challenge": "A prompt to write a continuation of the story",
  "cultural_element": "One cultural element from this language's culture embedded in the story"
}}

Write 4-5 paragraphs. Make the story genuinely compelling and imaginative, not a boring textbook exercise.
Adjust complexity for {level} level."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="creative",
                temperature=0.8,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("language.story_failed", error=str(exc))
            return {"error": str(exc), "title": {"target": "Story", "native": "Story"}}

    async def conversational_practice(
        self,
        *,
        target_language: str,
        native_language: str,
        scenario: str,
        level: str = "beginner",
        student_input: str = "",
    ) -> dict[str, Any]:
        """
        Engage in a live conversational practice session in the target language.
        Student sends a message → agent responds in target language with coaching.
        """
        system = f"""{SYSTEM_PROMPT}
You are currently in a conversational practice session.
Target language: {target_language}
Level: {level}
Scenario: {scenario}

Rules:
1. Respond primarily in {target_language} (level-appropriate)
2. After your response, add a 'coaching note' in {native_language}
3. Gently correct any errors in the student's input without interrupting the flow
4. Keep the conversation natural and contextually appropriate
5. Occasionally introduce new vocabulary naturally in context"""

        messages = [{"role": "system", "content": system}]
        if student_input:
            messages.append({"role": "user", "content": student_input})
        else:
            messages.append({"role": "user", "content": f"Start a {scenario} conversation with me in {target_language}."})

        try:
            resp = await self.llm.complete(
                messages=messages,
                task_type="conversation",
                temperature=0.75,
                max_tokens=600,
            )

            # Parse response to extract main response and coaching note
            content = resp.content
            coaching_note = ""
            if "**Coaching Note:**" in content:
                parts = content.split("**Coaching Note:**", 1)
                content = parts[0].strip()
                coaching_note = parts[1].strip()

            return {
                "response_target": content,
                "coaching_note": coaching_note,
                "scenario": scenario,
                "level": level,
            }
        except Exception as exc:
            logger.error("language.conversation_failed", error=str(exc))
            return {"response_target": "Namaskar! Aaj hum baat karenge.", "coaching_note": "Let's start simple.", "scenario": scenario}

    async def pronunciation_guide(
        self,
        *,
        target_language: str,
        text: str,
    ) -> dict[str, Any]:
        """Generate detailed pronunciation guidance for a word or sentence."""
        prompt = f"""Provide a comprehensive pronunciation guide for "{text}" in {target_language}.

Return JSON:
{{
  "text": "{text}",
  "phonetic_ipa": "IPA transcription",
  "syllable_breakdown": "Breakdown by syllable with stress marks",
  "sound_description": "Describe each sound in terms the student can understand",
  "mouth_position": "Tongue and lip position for difficult sounds",
  "sounds_like": "How it sounds relative to sounds the student likely knows",
  "common_mistakes": ["What non-native speakers typically get wrong"],
  "practice_sentence": "A sentence to practice the most difficult sound"
}}"""
        try:
            resp = await self.llm.complete(
                messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                task_type="fast",
                temperature=0.3,
                max_tokens=600,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            return {"error": str(exc), "text": text}
