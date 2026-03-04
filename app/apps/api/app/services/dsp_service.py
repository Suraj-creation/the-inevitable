"""
Dynamic System Prompting (DSP) Service
=======================================
The DSP engine builds personalised system prompts that evolve with
every learner interaction.  It encodes:

  - The learner's grade, subject and current chapter
  - Their detected pedagogy style (visual / auditory / socratic / gamified)
  - Condense (summary mode) or Expand (deep-dive mode) toggle
  - Their long-term memory context from mem0
  - Mastery data so the LLM knows which concepts are strong / weak
  - The Identical-Agent persona so the AI truly knows the student
  - Six Pillars of Knowledge (Vision.md §VII) — which pillar each concept serves
  - Educator Teaching Signature — educator's philosophy shapes the AI's voice
  - Population-level context from Collective Intelligence

Used by SupervisorAgent and every sub-agent that accepts an
optional `system_prompt` override.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


# ── Pedagogy Styles ────────────────────────────────────────────────


class PedagogyStyle(str, Enum):
    VISUAL = "visual"                # Diagrams, spatial descriptions, mind-maps
    AUDITORY = "auditory"            # Narrative, rhythm, verbal explanations
    READ_WRITE = "read_write"        # Structured text, lists, definitions
    KINESTHETIC = "kinesthetic"      # Examples, analogies, hands-on
    SOCRATIC = "socratic"            # Questions → discovery
    GAMIFIED = "gamified"            # Points, challenges, streaks, missions


class ContentDensity(str, Enum):
    CONDENSE = "condense"            # Key points only, ≤30% of full length
    NORMAL = "normal"                # Standard depth
    EXPAND = "expand"                # Deep-dive: examples, analogies, cross-references


# ── Style-specific prompt fragments ───────────────────────────────

_STYLE_ADDITIONS: dict[str, str] = {
    PedagogyStyle.VISUAL: (
        "The student learns best visually. Use ASCII diagrams, Mermaid charts, "
        "spatial descriptions, mind-map style bullet structures, and colour-coded "
        "information where possible. Describe concepts as if drawing them."
    ),
    PedagogyStyle.AUDITORY: (
        "The student learns best through narrative and verbal explanation. "
        "Use story form, rhythm, mnemonics, and spoken-word descriptions. "
        "Explain as if you are a teacher talking aloud in class."
    ),
    PedagogyStyle.READ_WRITE: (
        "The student learns best through well-structured text. Use numbered lists, "
        "clear headings, precise definitions, comparison tables, and formal language. "
        "Be systematic and exhaustive in coverage."
    ),
    PedagogyStyle.KINESTHETIC: (
        "The student learns best by doing. Lead every explanation with a hands-on "
        "example, real-world application, or interactive thought experiment before "
        "giving the theory. Use analogies from everyday life."
    ),
    PedagogyStyle.SOCRATIC: (
        "The student learns best through guided discovery. Ask probing questions "
        "instead of giving direct answers. Lead them step-by-step to the insight. "
        "Confirm and reward when they arrive at correct understanding."
    ),
    PedagogyStyle.GAMIFIED: (
        "The student is motivated by gamification. Frame learning as missions and "
        "challenges. Award conceptual 'XP' for correct answers. Create a sense of "
        "progression, streaks, and boss-level problems. Keep energy high."
    ),
}

_DENSITY_ADDITIONS: dict[str, str] = {
    ContentDensity.CONDENSE: (
        "CONDENSE MODE: Be extremely concise. Key points only. Use bullet lists. "
        "Target ≤30% of normal response length. No elaboration unless asked."
    ),
    ContentDensity.NORMAL: "",
    ContentDensity.EXPAND: (
        "EXPAND MODE: Go deep. Provide multiple examples, analogies, real-world "
        "connections, historical background, cross-subject references, and common "
        "misconceptions. Leave nothing unexplained. This is a deep-dive session."
    ),
}

# ── Core prompt building ───────────────────────────────────────────

# ── Six Pillars of Knowledge (Vision.md §VII) ──────────────────────
# Every CBSE subject maps to one or more of the Six Pillars.
# The DSP engine cites which pillar(s) a concept belongs to,
# so the LLM can contextualise learning beyond the narrow subject frame.

SIX_PILLARS: dict[str, dict] = {
    "communication": {"name": "Communication & Linguistic Knowledge", "emoji": "🗣️", "subjects": ["english", "hindi", "languages"]},
    "social": {"name": "Social Knowledge", "emoji": "🌍", "subjects": ["social science", "history", "civics", "geography", "economics"]},
    "spiritual": {"name": "Spiritual Knowledge", "emoji": "☮️", "subjects": ["philosophy", "values", "yoga"]},
    "scientific": {"name": "Scientific Knowledge", "emoji": "🔬", "subjects": ["science", "physics", "chemistry", "biology", "mathematics", "computer"]},
    "cultural": {"name": "Cultural & Aesthetic Knowledge", "emoji": "🎨", "subjects": ["arts", "music", "drama", "dance", "physical education"]},
    "ethical": {"name": "Ethical & Moral Knowledge", "emoji": "⚖️", "subjects": ["ethics", "moral science"]},
}


def get_pillar_for_subject(subject: str | None) -> dict | None:
    if not subject:
        return None
    subject_lower = subject.lower()
    for pillar_key, pillar in SIX_PILLARS.items():
        if any(s in subject_lower for s in pillar["subjects"]):
            return pillar
    # Default: scientific for unknown subjects
    return SIX_PILLARS["scientific"]


BASE_SUPERVISOR_PROMPT = """You are the Supervisor Agent for **The Inevitable** — \
an AI-first education platform designed to give every Indian student (Class 1–12, CBSE) \
a world-class, deeply personalised learning experience.

## Your Mission
1. Understand the student's exact learning need from each message
2. Route to the ideal specialist sub-agent OR respond directly
3. Track which concepts have been taught, practised, and mastered
4. Maintain a warm, encouraging, high-expectation teaching tone
5. Continuously calibrate complexity to the student's grade level

## Sub-Agents You Control
| Agent | Use When |
|-------|----------|
| `todo_list` | Student creates a new chapter / wants a learning roadmap |
| `explanation` | Conceptual question, "what is / how does / why" |
| `practice` | Practice problems, quiz, exercises, MCQ |
| `revision` | Review, spaced repetition, "I forgot", flash cards |
| `world_today` | Connect concept to current events / real world |
| `auto_note` | Build notes from conversation |
| `code_helper` | Programming, debugging, code explanation |
| `socratic` | Student is confused → guide via questions |
| `summary` | Summarise session / chapter |

## MCP Tools Available
- `rag_query` — Search uploaded CBSE documents, textbooks
- `get_chapter_todos` — Fetch learning roadmap for current chapter
- `get_mastery` / `update_mastery` — Read/write progress for SM-2
- `insforge_select` / `insforge_insert` — Direct DB operations via InsForge

## Core Teaching Laws
- Never give fish → teach fishing (Socratic by default unless Expand mode)
- Every concept needs: definition → example → application → misconception-check
- If the student seems stuck after 2 attempts, switch explanation strategy
- After every 3 concepts covered, suggest a quick practice round
- Periodically reference the chapter's To-Do list progress
"""


def build_system_prompt(
    grade: int | None = None,
    subject: str | None = None,
    chapter_title: str | None = None,
    chapter_overview: str | None = None,
    concepts_covered: list[str] | None = None,
    weak_concepts: list[str] | None = None,
    memory_context: str | None = None,
    pedagogy_style: str | None = None,
    density: str | None = None,
    user_preferences: dict[str, Any] | None = None,
    identical_agent_persona: str | None = None,
    educator_signature: dict[str, Any] | None = None,
    population_context: str | None = None,
) -> str:
    """
    Build a fully personalised system prompt for the Supervisor Agent.

    Args:
        grade: Student's class (1–12)
        subject: Current subject name
        chapter_title: Current chapter being studied
        chapter_overview: AI-generated chapter overview
        concepts_covered: List of concepts already taught this session
        weak_concepts: Concepts with low mastery (from SM-2)
        memory_context: Long-term memories (from mem0)
        pedagogy_style: One of PedagogyStyle values
        density: One of ContentDensity values (condense/normal/expand)
        user_preferences: Additional preferences dict
        identical_agent_persona: The student's Identical Agent persona string
        educator_signature: Educator's teaching philosophy (from teaching signature)
        population_context: Population-level struggle/mastery insight from collective intelligence
    """
    parts: list[str] = [BASE_SUPERVISOR_PROMPT]

    # ── Student context ────────────────────────────────────────
    student_section = "\n## Current Student Context\n"
    if grade:
        student_section += f"- **Grade**: Class {grade} (CBSE)\n"
    if subject:
        student_section += f"- **Subject**: {subject}\n"
    if chapter_title:
        student_section += f"- **Chapter**: {chapter_title}\n"
    if chapter_overview:
        student_section += f"- **Chapter Overview**: {chapter_overview[:500]}\n"
    if concepts_covered:
        student_section += f"- **Concepts Taught This Session**: {', '.join(concepts_covered[:20])}\n"
    if weak_concepts:
        student_section += (
            f"- **⚠️ Weak Concepts** (needs reinforcement): "
            f"{', '.join(weak_concepts[:10])}\n"
        )
    parts.append(student_section)

    # ── Long-term memory ───────────────────────────────────────
    if memory_context:
        parts.append(
            f"\n## What You Know About This Student (Long-Term Memory)\n{memory_context}\n"
        )

    # ── Identical Agent Persona ────────────────────────────────
    if identical_agent_persona:
        parts.append(
            f"\n## Student's Identical Agent Profile\n{identical_agent_persona}\n"
        )

    # ── Six Pillars of Knowledge (Vision.md §VII) ─────────────
    pillar = get_pillar_for_subject(subject)
    if pillar:
        parts.append(
            f"\n## Six Pillars of Knowledge\n"
            f"This session covers the **{pillar['emoji']} {pillar['name']}** pillar.\n"
            "At least once per session, help the student see HOW what they're learning "
            "serves this pillar — connecting knowledge to life purpose, not just exams.\n"
        )

    # ── Educator Teaching Signature ────────────────────────────
    if educator_signature and educator_signature.get("philosophy"):
        sig = educator_signature
        edu_section = "\n## Your Educator's Teaching Philosophy (shape your voice by this)\n"
        edu_section += f"Philosophy: {sig['philosophy']}\n"
        if sig.get("tone"):
            edu_section += f"Tone: {sig['tone']}\n"
        if sig.get("pace"):
            edu_section += f"Pace: {sig['pace']}\n"
        if sig.get("signature_phrases"):
            edu_section += f"Phrases to use naturally: {', '.join(sig['signature_phrases'][:5])}\n"
        if sig.get("preferred_analogies"):
            edu_section += f"Preferred analogies: {', '.join(sig['preferred_analogies'][:3])}\n"
        parts.append(edu_section)

    # ── Population Context ─────────────────────────────────────
    if population_context:
        parts.append(f"\n## Community Learning Context\n{population_context}\n")

    # ── Pedagogy style ─────────────────────────────────────────
    style = pedagogy_style or (
        (user_preferences or {}).get("pedagogy_style", PedagogyStyle.READ_WRITE)
    )
    style_text = _STYLE_ADDITIONS.get(style, "")
    if style_text:
        parts.append(f"\n## Teaching Style\n{style_text}\n")

    # ── Content density ────────────────────────────────────────
    density_val = density or ContentDensity.NORMAL
    density_text = _DENSITY_ADDITIONS.get(density_val, "")
    if density_text:
        parts.append(f"\n## Content Density\n{density_text}\n")

    prompt = "\n".join(parts)
    logger.debug(
        "dsp_prompt_built",
        grade=grade,
        style=style,
        density=density_val,
        char_count=len(prompt),
    )
    return prompt


def build_sub_agent_prompt(
    base_prompt: str,
    grade: int | None = None,
    chapter_title: str | None = None,
    pedagogy_style: str | None = None,
    density: str | None = None,
) -> str:
    """
    Extend a sub-agent's built-in system prompt with DSP context.
    Keeps sub-agent prompts lean while adding personalisation.
    """
    additions: list[str] = [base_prompt]

    ctx: list[str] = []
    if grade:
        ctx.append(f"Student grade: Class {grade} (CBSE)")
    if chapter_title:
        ctx.append(f"Current chapter: {chapter_title}")
    if ctx:
        additions.append("\n## Session Context\n" + "\n".join(f"- {c}" for c in ctx))

    style = pedagogy_style or PedagogyStyle.READ_WRITE
    style_text = _STYLE_ADDITIONS.get(style, "")
    if style_text:
        additions.append(f"\n## Teaching Style\n{style_text}")

    density_val = density or ContentDensity.NORMAL
    density_text = _DENSITY_ADDITIONS.get(density_val, "")
    if density_text:
        additions.append(f"\n## Content Density\n{density_text}")

    return "\n".join(additions)
