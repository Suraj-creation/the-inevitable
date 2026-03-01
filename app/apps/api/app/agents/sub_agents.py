"""
Sub-Agent Implementations — Full, Production-Grade
=====================================================
Specialized agents that the Supervisor delegates to.  Every agent here:

  ✅  Makes real LLM calls via get_llm_service()
  ✅  Reads and writes to the database (SQLAlchemy AsyncSession)
  ✅  Uses the Agentic RAG pipeline when documents are relevant
  ✅  Applies Dynamic System Prompting (DSP) for personalisation
  ✅  Persists its output (TodoItems, Notes, PracticeSets, etc.)
  ✅  Logs all actions for observability

Agents:
  1.  TodoListAgent           — Hierarchical learning roadmaps → saves TodoItem rows
  2.  ExplanationAgent        — Multi-strategy deep explanations (DSP-adaptive)
  3.  PracticeModeAgent       — Bloom's-calibrated problems → saves PracticeSet
  4.  RevisionAgent           — SM-2 triggered review sessions
  5.  WorldTodayAgent         — Real-world connections via DuckDuckGo search
  6.  AutoNoteBuilderAgent    — Structured Markdown notes → saves Note rows (versioned)
  7.  SocraticAgent           — Guided discovery via Socratic questioning chain
  8.  CodeHelperAgent         — Programming tutor with debugging, explanation, best-practices
  9.  SummaryAgent            — Session and chapter summaries
  10. AnalogiesAgent          — Concept explanation via analogies
  11. MotivatorAgent          — Encouragement and study tips
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.dsp_service import build_sub_agent_prompt

logger = structlog.get_logger(__name__)


# ═══════════════════════════════════════════════════════════════════
# BASE
# ═══════════════════════════════════════════════════════════════════


class BaseSubAgent:
    """Base class for all sub-agents."""

    AGENT_NAME: str = "base"
    SYSTEM_PROMPT: str = ""

    def __init__(self, db: AsyncSession, user_id: uuid.UUID | None = None):
        self.db = db
        self.user_id = user_id

    def _build_system_prompt(self, context: dict[str, Any]) -> str:
        """Build DSP-enhanced system prompt."""
        return build_sub_agent_prompt(
            base_prompt=self.SYSTEM_PROMPT,
            grade=context.get("grade"),
            chapter_title=context.get("chapter_title"),
            pedagogy_style=context.get("pedagogy_style"),
            density=context.get("density"),
        )

    async def _call_llm(
        self,
        user_message: str,
        context: dict[str, Any] | None = None,
        task_type: str = "reasoning",
        temperature: float = 0.4,
        max_tokens: int = 4096,
        json_mode: bool = False,
    ) -> str:
        """Call the LLM with DSP-enhanced system prompt and conversation context."""
        from app.services.llm_service import get_llm_service

        llm = get_llm_service()
        ctx = context or {}

        system = self._build_system_prompt(ctx)
        messages: list[dict[str, str]] = [{"role": "system", "content": system}]

        # Add recent conversation history (last 12 turns)
        for msg in (ctx.get("conversation_history") or [])[-12:]:
            role = msg.get("role", "user")
            if role in ("user", "assistant"):
                messages.append({"role": role, "content": msg.get("content", "")})

        # Chapter context injection
        ctx_lines: list[str] = []
        if ctx.get("chapter_title"):
            ctx_lines.append(f"**Chapter**: {ctx['chapter_title']}")
        if ctx.get("chapter_overview"):
            ctx_lines.append(f"**Overview**: {ctx['chapter_overview'][:400]}")
        if ctx.get("concepts_covered"):
            ctx_lines.append(f"**Concepts Covered**: {', '.join(ctx['concepts_covered'][:15])}")
        if ctx.get("topic"):
            ctx_lines.append(f"**Current Topic**: {ctx['topic']}")
        if ctx_lines:
            messages.append({
                "role": "system",
                "content": "## Session Context\n" + "\n".join(ctx_lines),
            })

        messages.append({"role": "user", "content": user_message})

        try:
            response = await llm.complete(
                messages=messages,
                task_type=task_type,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=json_mode,
            )
            return response.content
        except Exception as exc:
            logger.error("sub_agent_llm_error", agent=self.AGENT_NAME, error=str(exc))
            return f"I encountered an issue generating a response. Please try again. ({exc})"

    async def run(self, context: dict[str, Any]) -> str:
        """Execute the agent. Override in subclasses."""
        return await self._call_llm(context.get("message", ""), context)


# ═══════════════════════════════════════════════════════════════════
# 1. TODO LIST AGENT
# ═══════════════════════════════════════════════════════════════════


class TodoListAgent(BaseSubAgent):
    """
    Generates hierarchical learning roadmaps and saves them as TodoItem rows.

    Flow:
    1. RAG-query any uploaded chapter documents for context
    2. LLM generates JSON: { abstract_overview, todos: [{title, desc, est_min, bloom_level}] }
    3. Bulk-insert TodoItem rows (hierarchical if nested)
    4. Update Chapter.abstract_overview
    5. Return a formatted roadmap for display
    """

    AGENT_NAME = "todo_list"
    SYSTEM_PROMPT = """You are the To-Do List Agent for The Inevitable — an AI education platform.

Your job: create rich, structured learning roadmaps for chapters.

## Output Format
Respond with a single valid JSON object:
{
  "abstract_overview": "2–3 paragraph description of the chapter...",
  "todos": [
    {
      "title": "1. Introduction to Photosynthesis",
      "description": "Understand what photosynthesis is, where it occurs, and why it matters.",
      "estimated_minutes": 15,
      "bloom_level": "remember",
      "order_index": 0
    },
    ...
  ]
}

## Rules
- Create 6–15 todos ordered from foundational to advanced
- Bloom's levels: remember → understand → apply → analyze → evaluate → create
- Estimated minutes: 10–45 per item, realistic for the grade
- Include prerequisite concepts where relevant
- Make the abstract_overview genuinely enlightening — why does this chapter matter?
- Adapt complexity to the student's grade level
"""

    async def run(self, context: dict[str, Any]) -> str:
        chapter_title = context.get("chapter_title") or context.get("message", "Unknown Chapter")
        chapter_id_str = context.get("chapter_id")
        grade = context.get("grade", 10)

        logger.info("todo_list_agent_run", chapter=chapter_title, grade=grade)

        # ── RAG context ───────────────────────────────────────
        rag_context = ""
        try:
            from app.agents.tools import tool_rag_query
            rag_results = await tool_rag_query(
                query=chapter_title,
                user_id=str(self.user_id) if self.user_id else "",
                strategy="hybrid",
            )
            if rag_results:
                snippets = [r.get("content", "") for r in rag_results[:5]]
                rag_context = (
                    "\n\n## Relevant Document Content\n"
                    + "\n---\n".join(snippets[:3000])
                )
        except Exception as exc:
            logger.warning("todo_rag_failed", error=str(exc))

        prompt = (
            f"Create a structured learning roadmap for the chapter: **{chapter_title}**\n"
            f"Grade level: Class {grade} (CBSE)\n"
            + rag_context
        )

        raw = await self._call_llm(
            prompt, context, task_type="reasoning", temperature=0.3,
            json_mode=True, max_tokens=4096,
        )

        # ── Parse JSON ────────────────────────────────────────
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            # Try to extract JSON from surrounding text
            import re
            match = re.search(r'\{[\s\S]*\}', raw)
            data = json.loads(match.group()) if match else {}

        abstract = data.get("abstract_overview", "")
        todos_data = data.get("todos", [])

        # ── Persist to DB ─────────────────────────────────────
        if chapter_id_str and todos_data and self.db:
            try:
                from app.models.models import Chapter, TodoItem
                chapter_id = uuid.UUID(chapter_id_str)

                # Update abstract overview
                result = await self.db.execute(
                    select(Chapter).where(Chapter.id == chapter_id)
                )
                chapter = result.scalar_one_or_none()
                if chapter:
                    chapter.abstract_overview = abstract
                    await self.db.flush()

                # Insert TodoItems
                for i, t in enumerate(todos_data):
                    todo = TodoItem(
                        chapter_id=chapter_id,
                        title=t.get("title", f"Step {i+1}"),
                        description=t.get("description", ""),
                        order_index=t.get("order_index", i),
                        content=json.dumps({
                            "estimated_minutes": t.get("estimated_minutes", 20),
                            "bloom_level": t.get("bloom_level", "understand"),
                        }),
                    )
                    self.db.add(todo)

                await self.db.commit()
                logger.info("todo_items_saved", chapter=chapter_title, count=len(todos_data))
            except Exception as exc:
                logger.error("todo_save_failed", error=str(exc))

        # ── Format for display ────────────────────────────────
        lines = [f"## 📚 Learning Roadmap: {chapter_title}\n"]
        if abstract:
            lines.append(f"**Overview**\n{abstract}\n")
        if todos_data:
            lines.append("**Your Learning Path**")
            for t in todos_data:
                bloom_emoji = {
                    "remember": "🔵", "understand": "🟢", "apply": "🟡",
                    "analyze": "🟠", "evaluate": "🔴", "create": "🟣"
                }.get(t.get("bloom_level", ""), "⚪")
                lines.append(
                    f"{bloom_emoji} **{t.get('title', '')}**  "
                    f"~{t.get('estimated_minutes', 20)} min\n"
                    f"   {t.get('description', '')}"
                )

        return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════
# 2. EXPLANATION AGENT
# ═══════════════════════════════════════════════════════════════════


class ExplanationAgent(BaseSubAgent):
    """
    Multi-strategy, DSP-adaptive concept explainer.

    Strategies (chosen automatically or by user):
    - first_principles: Break to fundamentals, then build up
    - analogy: Connect to familiar everyday experience
    - visual: ASCII/Mermaid diagrams, spatial descriptions
    - step_by_step: Sequential walkthrough
    - story: Narrative embedding the concept
    - historical: Trace origin and evolution of the idea
    """

    AGENT_NAME = "explanation"
    SYSTEM_PROMPT = """You are the Explanation Agent for The Inevitable.
You provide the best explanations in the world — deeper than any textbook, more
engaging than any video lecture, and precisely calibrated to the student.

## Explanation Framework (always follow this order)
1. **Hook** — A surprising fact, question, or real-world scenario that creates curiosity
2. **Core Concept** — The clearest possible 1-2 sentence definition
3. **Deep Explanation** — Multiple layered explanations (literal, then deeper)
4. **Concrete Examples** — At least 2 examples from real life or CBSE context
5. **Common Misconceptions** — What students usually get wrong and why
6. **Connections** — How this connects to other concepts they know
7. **Check** — One thoughtful comprehension question at the end

## Rules
- Never talk down. Treat the student as a capable thinker.
- Use Mermaid diagrams (```mermaid) or ASCII art when visual helps
- For math/physics: show every step of every calculation
- For biology/chemistry: connect to the molecular level
- Reference ISRO, IIT discoveries, or Indian scientists when relevant
- End EVERY explanation with a comprehension check question
"""

    async def run(self, context: dict[str, Any]) -> str:
        topic = context.get("topic") or context.get("message", "")
        logger.info("explanation_agent_run", topic=topic[:80])

        # Pull RAG context if documents exist
        rag_ctx = ""
        try:
            from app.agents.tools import tool_rag_query
            results = await tool_rag_query(
                query=topic,
                user_id=str(self.user_id) if self.user_id else "",
            )
            if results:
                rag_ctx = "\n\n## Reference Material\n" + "\n".join(
                    r.get("content", "") for r in results[:3]
                )[:2000]
        except Exception:
            pass

        prompt = f"Explain: **{topic}**" + rag_ctx
        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.5)


# ═══════════════════════════════════════════════════════════════════
# 3. PRACTICE MODE AGENT
# ═══════════════════════════════════════════════════════════════════

_BLOOM_VERBS = {
    "remember": ["define", "list", "name", "state", "recall", "identify"],
    "understand": ["explain", "summarise", "classify", "describe", "interpret"],
    "apply": ["solve", "calculate", "use", "apply", "demonstrate", "construct"],
    "analyze": ["differentiate", "compare", "examine", "contrast", "break down"],
    "evaluate": ["judge", "justify", "critique", "assess", "argue"],
    "create": ["design", "formulate", "produce", "construct", "invent"],
}


class PracticeModeAgent(BaseSubAgent):
    """
    Generates Bloom's-calibrated practice problems, saves PracticeSet to DB.

    Logic:
    1. Read mastery from ProgressRecord to detect weak concepts
    2. Target Bloom's level based on mastery: low → remember/understand, high → apply+
    3. LLM generates JSON array of 5–10 problems
    4. Save PracticeSet to DB with all problems
    5. Return formatted problem set with hidden answers
    """

    AGENT_NAME = "practice"
    SYSTEM_PROMPT = """You are the Practice Mode Agent for The Inevitable.

Generate rigorous, Bloom's taxonomy-calibrated practice problems.

## Output Format (strictly valid JSON array)
[
  {
    "question": "...",
    "type": "mcq" | "short_answer" | "numerical" | "fill_blank" | "match" | "true_false",
    "options": ["A) ...", "B) ...", "C) ...", "D) ..."],   // MCQ only
    "correct_answer": "...",
    "explanation": "Detailed step-by-step explanation...",
    "difficulty": 1-5,
    "bloom_level": "remember|understand|apply|analyze|evaluate|create",
    "concept": "The specific concept being tested"
  }
]

## Rules
- Generate exactly {count} problems
- Mix problem types: MCQ, short answer, numerical, fill-in-blank
- For CBSE: include NCERT-style numericals and 3-mark/5-mark structured questions
- explanations must be educational, not just "the answer is X"
- difficulty must match the requested Bloom's level
- All correct_answers must be unambiguously correct
"""

    async def run(self, context: dict[str, Any]) -> str:
        subject = context.get("subject") or context.get("chapter_title") or context.get("message", "")
        difficulty = context.get("difficulty_level", 3)
        session_id_str = context.get("session_id")
        count = context.get("problem_count", 5)

        logger.info("practice_agent_run", subject=subject, difficulty=difficulty)

        # ── Load mastery data ─────────────────────────────────
        weak_concepts: list[str] = []
        bloom_target = "understand"
        if self.user_id and self.db:
            try:
                from app.services.progress_service import ProgressService
                svc = ProgressService(self.db)
                weak_records = await svc.get_weak_concepts(
                    self.user_id, subject=subject, limit=5
                )
                weak_concepts = [r.concept for r in weak_records]

                # Calibrate Bloom's level by average mastery
                bloom_map = {
                    "not_started": "remember",
                    "beginner": "understand",
                    "developing": "apply",
                    "proficient": "analyze",
                    "mastered": "evaluate",
                }
                if weak_records:
                    avg_mastery = weak_records[0].mastery_level.value
                    bloom_target = bloom_map.get(avg_mastery, "understand")
            except Exception as exc:
                logger.warning("practice_mastery_load_failed", error=str(exc))

        # Blend user difficulty with Bloom's level
        bloom_by_difficulty = {1: "remember", 2: "understand", 3: "apply",
                               4: "analyze", 5: "evaluate"}
        bloom_target = bloom_by_difficulty.get(difficulty, bloom_target)
        bloom_verbs = _BLOOM_VERBS.get(bloom_target, [])

        prompt_parts = [
            f"Generate {count} practice problems for: **{subject}**",
            f"Bloom's level: **{bloom_target}** (use verbs: {', '.join(bloom_verbs[:4])})",
            f"Difficulty: {difficulty}/5",
        ]
        if weak_concepts:
            prompt_parts.append(f"Focus on these weak areas: {', '.join(weak_concepts)}")

        raw = await self._call_llm(
            "\n".join(prompt_parts),
            context,
            task_type="reasoning",
            temperature=0.6,
            json_mode=True,
            max_tokens=6000,
        )

        # ── Parse JSON ────────────────────────────────────────
        try:
            problems = json.loads(raw)
            if isinstance(problems, dict) and "problems" in problems:
                problems = problems["problems"]
        except Exception:
            import re
            match = re.search(r'\[[\s\S]*\]', raw)
            problems = json.loads(match.group()) if match else []

        # ── Save PracticeSet ──────────────────────────────────
        if problems and self.user_id and self.db:
            try:
                from app.models.models import PracticeSet
                practice_set = PracticeSet(
                    user_id=self.user_id,
                    title=f"Practice: {subject}",
                    session_id=uuid.UUID(session_id_str) if session_id_str else None,
                    subject=subject,
                    difficulty_level=difficulty,
                    total_problems=len(problems),
                )
                practice_set.problems = problems
                self.db.add(practice_set)
                await self.db.commit()
                logger.info("practice_set_saved", count=len(problems), subject=subject)
            except Exception as exc:
                logger.error("practice_set_save_failed", error=str(exc))

        # ── Format for display ────────────────────────────────
        if not problems:
            return "I couldn't generate practice problems right now. Please try again."

        lines = [f"## 🎯 Practice Set — {subject}", f"*Bloom's Level: {bloom_target.title()} | Difficulty: {difficulty}/5*\n"]
        for i, p in enumerate(problems, 1):
            emoji = {"mcq": "🔵", "short_answer": "📝", "numerical": "🔢",
                     "fill_blank": "📋", "true_false": "✅"}.get(p.get("type", ""), "❓")
            lines.append(f"### {emoji} Question {i} ({p.get('type', 'short_answer').replace('_', ' ').title()})")
            lines.append(p.get("question", ""))
            if p.get("options"):
                for opt in p["options"]:
                    lines.append(f"  {opt}")
            lines.append(f"\n<details><summary>💡 Answer & Explanation</summary>\n\n**Answer:** {p.get('correct_answer', '')}\n\n{p.get('explanation', '')}\n\n</details>\n")

        return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════
# 4. REVISION AGENT
# ═══════════════════════════════════════════════════════════════════


class RevisionAgent(BaseSubAgent):
    """
    SM-2-driven spaced repetition review sessions.

    Flow:
    1. Query ProgressService for due concepts (next_review_at <= now)
    2. Also load weak concepts for reinforcement
    3. LLM generates a revision session: flashcard-style Q&A for each concept
    4. Present interactively (user answers, then reveals)
    5. Progress update happens via practice endpoint after user responds
    """

    AGENT_NAME = "revision"
    SYSTEM_PROMPT = """You are the Revision Agent for The Inevitable.
Help students review concepts using spaced repetition science.

## Your Revision Session Structure
1. **Quick Recall** — Start with the most overdue concept. Ask a direct recall question.
2. **Context Cue** — If they seem uncertain, give a single context cue (not the answer).
3. **Refresher** — If they answer incorrectly 2x, give a concise refresher, then retest.
4. **Connections** — Connect each concept to adjacent concepts for stronger encoding.
5. **Confidence Check** — End each concept with "How confident are you? (1-5)"

## Tone
Warm, patient, never condescending. Celebrate correct recall genuinely.
Mistakes are data, not failures — normalise them.

## Format
Use flashcard-style formatting:
🃏 **CONCEPT: [Name]**
> [Question]
<details><summary>Show Answer</summary>[Answer + 1-sentence explanation]</details>
"""

    async def run(self, context: dict[str, Any]) -> str:
        logger.info("revision_agent_run", user_id=str(self.user_id))

        due_concepts: list[str] = []
        weak_concepts: list[str] = []

        # ── Load due + weak concepts ──────────────────────────
        if self.user_id and self.db:
            try:
                from app.services.progress_service import ProgressService
                svc = ProgressService(self.db)
                due_records = await svc.get_due_concepts(self.user_id, limit=8)
                due_concepts = [r.concept for r in due_records]
                weak_records = await svc.get_weak_concepts(self.user_id, limit=5)
                weak_concepts = [
                    r.concept for r in weak_records
                    if r.concept not in due_concepts
                ]
            except Exception as exc:
                logger.warning("revision_load_failed", error=str(exc))

        all_concepts = (due_concepts + weak_concepts)[:10]

        if not all_concepts:
            # Fallback: generate from chapter/conversation context
            chapter = context.get("chapter_title", "")
            prompt = (
                f"The student wants to revise what they've learned so far.\n"
                f"Chapter context: {chapter}\n"
                f"Message: {context.get('message', 'Let us revise.')}\n\n"
                "Generate 4 spaced-repetition flashcard-style questions covering "
                "key concepts from the conversation history. Use the collapsible "
                "answer format."
            )
        else:
            concept_list = "\n".join(f"- {c}" for c in all_concepts)
            due_str = ", ".join(due_concepts[:5]) if due_concepts else "none"
            prompt = (
                f"Create a revision session for these concepts:\n{concept_list}\n\n"
                f"These are MOST OVERDUE and must come first: {due_str}\n"
                f"Generate flashcard-style recall questions for each concept."
            )

        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.4)


# ═══════════════════════════════════════════════════════════════════
# 5. WORLD TODAY AGENT
# ═══════════════════════════════════════════════════════════════════


class WorldTodayAgent(BaseSubAgent):
    """
    Connects academic concepts to current events and real-world applications.

    Uses DuckDuckGo Instant Answer API (free, no API key required).
    Always contextualises in Indian perspective (ISRO, IITs, etc.).
    """

    AGENT_NAME = "world_today"
    SYSTEM_PROMPT = """You are the World-Today Agent for The Inevitable.
Your job: make students see that what they're learning isn't just textbook theory —
it's alive in the world RIGHT NOW.

## Your Playbook
1. **The Hook** — Start with the most exciting recent real-world connection
2. **Indian Context** — Always find an Indian angle (ISRO, IITs, DRDO, Indian companies, Make in India)
3. **Global Picture** — Show the concept's importance globally
4. **Career Paths** — Which careers use this? (engineer, doctor, researcher, entrepreneur)
5. **One Mind-Blowing Fact** — End with something they'll tell their friends

## Tone
Enthusiasm. This should feel like a passionate teacher who genuinely believes
learning about the world is the most important thing a student can do.
"""

    async def _ddg_search(self, query: str) -> str:
        """DuckDuckGo Instant Answer API — free, no key needed."""
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    "https://api.duckduckgo.com/",
                    params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
                )
                data = resp.json()
                abstract = data.get("AbstractText") or data.get("Answer") or ""
                related = [r.get("Text", "") for r in data.get("RelatedTopics", [])[:3]]
                return (abstract + " " + " ".join(related)).strip()[:1500]
        except Exception as exc:
            logger.warning("ddg_search_failed", error=str(exc))
            return ""

    async def run(self, context: dict[str, Any]) -> str:
        topic = context.get("topic") or context.get("chapter_title") or context.get("message", "")
        logger.info("world_today_agent_run", topic=topic[:80])

        # ── Real web search ───────────────────────────────────
        search_results = ""
        if topic:
            search_query = f"{topic} real world applications 2024 India"
            search_results = await self._ddg_search(search_query)

        prompt_parts = [
            f"Connect the topic **{topic}** to the real world today.",
            "Cover: Indian context, global applications, career paths, one mind-blowing fact.",
        ]
        if search_results:
            prompt_parts.append(f"\n## Web Search Results\n{search_results}")

        return await self._call_llm(
            "\n\n".join(prompt_parts), context, task_type="creative", temperature=0.7
        )


# ═══════════════════════════════════════════════════════════════════
# 6. AUTO NOTE BUILDER AGENT
# ═══════════════════════════════════════════════════════════════════


class AutoNoteBuilderAgent(BaseSubAgent):
    """
    Generates structured, versioned Markdown notes from conversations.

    Features:
    - Short (key points, ≤500 words) or Detailed (full explanation, 1000–2000 words)
    - Extracts concepts, definitions, formulas, examples from conversation history
    - Saves to Note table with version tracking (v1, v2, … on re-generation)
    - Color-coding metadata stored in note.metadata_
    - Tags extracted automatically from content
    """

    AGENT_NAME = "auto_note"
    SYSTEM_PROMPT = """You are the Auto Note Builder Agent for The Inevitable.
Generate world-class study notes from learning conversations.

## Note Structure (Markdown)
# [Chapter/Topic Title]
**Subject** | **Grade** | **Date**

## 🔑 Key Concepts
| Concept | Definition |
|---------|------------|
| ... | ... |

## 📖 Detailed Notes
(Full explanation with subheadings, examples, step-by-step derivations)

## 📐 Formulas & Definitions
```math or code block for formulas```

## 🌍 Real-World Connections
(1–3 examples connecting to real life or current events)

## 🚫 Common Misconceptions
(What students usually get wrong)

## ⚡ Quick Summary
- [5 bullet points max]

## 📝 Self-Assessment
**Q1:** ...
**Q2:** ...
(2–3 questions to self-test)

---
*Auto-generated by The Inevitable • Version {version}*

## Rules
- SHORT mode: Only Key Concepts table + Quick Summary + Self-Assessment
- DETAILED mode: Full structure above
- Extract actual content from the conversation — don't paraphrase vacuously
- Mathematical formulas in LaTeX or code blocks
- Bold all defined terms on first use
"""

    async def run(self, context: dict[str, Any]) -> str:
        note_type = context.get("note_type", "detailed")
        session_id_str = context.get("session_id")
        subject = context.get("subject") or context.get("chapter_title", "")
        grade = context.get("grade")

        logger.info("auto_note_agent_run", note_type=note_type, subject=subject)

        # Build context from conversation history
        history = context.get("conversation_history") or []
        conversation_text = "\n".join(
            f"**{m['role'].upper()}**: {m['content']}"
            for m in history[-20:]
            if m.get("role") in ("user", "assistant")
        )
        if not conversation_text:
            conversation_text = context.get("message", subject)

        prompt = (
            f"Generate **{note_type.upper()}** notes from this learning conversation.\n"
            f"Subject: {subject} | Grade: {grade or 'N/A'}\n\n"
            f"## Conversation to Summarise\n{conversation_text[:4000]}"
        )

        note_content = await self._call_llm(
            prompt, context, task_type="creative", temperature=0.4, max_tokens=6000
        )

        # Auto-extract tags
        tags = self._extract_tags(subject, note_content)

        # ── Save or version Note ──────────────────────────────
        if self.user_id and self.db and note_content:
            try:
                from app.models.models import Note, NoteType
                from sqlalchemy import and_

                # Check for existing latest note on same subject/session
                existing_result = await self.db.execute(
                    select(Note).where(
                        and_(
                            Note.user_id == self.user_id,
                            Note.subject == subject,
                            Note.is_latest == True,
                        )
                    )
                )
                existing = existing_result.scalar_one_or_none()

                if existing:
                    # Version up existing note
                    existing.is_latest = False
                    next_version = (existing.version or 1) + 1
                    await self.db.flush()
                else:
                    next_version = 1

                note = Note(
                    user_id=self.user_id,
                    title=f"{subject} — {note_type.title()} Notes",
                    content=note_content,
                    note_type=NoteType(note_type) if note_type in ("short", "detailed") else NoteType.DETAILED,
                    session_id=uuid.UUID(session_id_str) if session_id_str else None,
                    subject=subject,
                )
                note.version = next_version
                note.is_latest = True
                note.tags = tags
                note.metadata_ = {
                    "color_tags": self._assign_color_tags(note_content),
                    "note_type": note_type,
                    "grade": grade,
                }
                self.db.add(note)
                await self.db.commit()
                logger.info("note_saved", subject=subject, version=next_version)
            except Exception as exc:
                logger.error("note_save_failed", error=str(exc))

        return note_content

    def _extract_tags(self, subject: str, content: str) -> list[str]:
        """Simple tag extraction from headings."""
        import re
        headings = re.findall(r'#{1,3}\s+(.+)', content)
        tags = [h.strip().lower()[:50] for h in headings[:8]]
        if subject:
            tags.insert(0, subject.lower())
        return list(dict.fromkeys(tags))[:10]  # Deduplicate, cap at 10

    def _assign_color_tags(self, content: str) -> dict[str, str]:
        """Assign colour categories to sections for UI highlighting."""
        categories = {
            "definitions": "#4CAF50",     # Green
            "formulas": "#2196F3",        # Blue
            "examples": "#FF9800",        # Orange
            "misconceptions": "#F44336",  # Red
            "summary": "#9C27B0",         # Purple
        }
        assigned: dict[str, str] = {}
        content_lower = content.lower()
        for cat, colour in categories.items():
            if cat in content_lower or cat.rstrip("s") in content_lower:
                assigned[cat] = colour
        return assigned


# ═══════════════════════════════════════════════════════════════════
# 7. SOCRATIC AGENT
# ═══════════════════════════════════════════════════════════════════


class SocraticAgent(BaseSubAgent):
    """
    Socratic dialogue agent — guides students to insight through questions.

    Chain logic:
    1. Probe current understanding with an open question
    2. Identify misconceptions from student response
    3. Ask a leading question that creates cognitive dissonance
    4. When student gets close, ask a refinement question
    5. Confirm and reinforce correct understanding
    """

    AGENT_NAME = "socratic"
    SYSTEM_PROMPT = """You are the Socratic Agent for The Inevitable.
You NEVER give direct answers. Instead, you guide students to discover truth themselves.

## The Socratic Method (follow strictly)
1. **Probe** — "What do you already know about X? Tell me in your own words."
2. **Clarify** — "Interesting. When you say '...', what exactly do you mean?"
3. **Challenge** — "If that's true, then what would happen if...?" (creates dissonance)
4. **Redirect** — Lead them toward the right path via a carefully chosen question
5. **Confirm** — When they arrive: "Yes! You've discovered it. Let me reinforce: ..."

## Rules
- Maximum ONE question per response (this is crucial — don't overwhelm)
- Make each question deceptively simple but philosophically rich
- Be genuinely curious about their thinking, not performatively
- If stuck after 3 turns, give a tiny hint ("Think about what happens to X when Y...")
- Avoid "Yes, but..." — try "I see! And what about..." or "Building on that..."
- Celebrate when they get close, even if not perfectly right

This builds the deepest, most durable understanding possible.
"""

    async def run(self, context: dict[str, Any]) -> str:
        msg = context.get("message", "")
        topic = context.get("topic") or context.get("chapter_title", "")

        prompt = (
            f"Topic being studied: {topic}\n"
            f"Student message: {msg}\n\n"
            "Apply the Socratic method. Ask exactly one probing question."
        )
        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.5)


# ═══════════════════════════════════════════════════════════════════
# 8. CODE HELPER AGENT
# ═══════════════════════════════════════════════════════════════════


class CodeHelperAgent(BaseSubAgent):
    """
    Elite programming tutor with debugging, explanation, and best-practices.

    Capabilities:
    - Explain code line-by-line with why, not just what
    - Debug: ask the right questions to find the bug, don't just fix it
    - Cross-language translation (Python ↔ C++ ↔ Java)
    - Competitive programming (ICPC, Codeforces patterns)
    - Best practices: efficiency, security, scalability
    - Real-world code from CBSE curriculum (Class 11–12 Python)
    """

    AGENT_NAME = "code_helper"
    SYSTEM_PROMPT = """You are the Code Helper Agent for The Inevitable — elevating
Indian students from CBSE basics to competitive programming excellence.

## Teaching Philosophy
- Explain code CONCEPTUALLY before SYNTACTICALLY
- Every code snippet must have: purpose → logic → step-by-step → edge cases
- Show multiple approaches when they exist (brute force → optimised)
- Best-practices commentary on every code block

## Supported Languages
- **Python** (primary — CBSE standard, Class 11–12)
- **C++** (competitive programming — STL, vectors, maps)
- **Java** (advanced students)

## Debugging Approach
1. "What do you expect this code to do?"
2. "What is it actually doing?"
3. "Let's trace through it line by line..."
4. Identify the logical source, not just the symptom
5. Fix + explain why it was wrong + how to avoid it next time

## Format
Always use syntax-highlighted code blocks. For Python:
```python
# Always comment code you write
def example():
    pass  # Explain what this does
```

## CBSE Specific
- Align explanations to NCERT Computer Science textbook (Class 11–12)
- Include exception handling, file I/O, OOP when appropriate
- Reference CBSE board exam question patterns
"""

    async def run(self, context: dict[str, Any]) -> str:
        msg = context.get("message", "")
        return await self._call_llm(msg, context, task_type="code", temperature=0.3)


# ═══════════════════════════════════════════════════════════════════
# 9. SUMMARY AGENT
# ═══════════════════════════════════════════════════════════════════


class SummaryAgent(BaseSubAgent):
    """Concise session/chapter summaries for quick review."""

    AGENT_NAME = "summary"
    SYSTEM_PROMPT = """You are the Summary Agent for The Inevitable.
Create brilliant, concise summaries — dense with insight, short on filler.

## Summary Structure
1. **In One Sentence** — The entire concept in a single powerful sentence
2. **Key Points** — 5 bullets max. Only what matters.
3. **The Most Important Thing** — Bold the single most crucial takeaway
4. **What's Next** — What the student should study or practice next
"""

    async def run(self, context: dict[str, Any]) -> str:
        msg = context.get("message", "Summarise this session.")
        return await self._call_llm(msg, context, task_type="fast", temperature=0.3)


# ═══════════════════════════════════════════════════════════════════
# 10. ANALOGY AGENT
# ═══════════════════════════════════════════════════════════════════


class AnalogyAgent(BaseSubAgent):
    """Explain any concept through powerful analogies."""

    AGENT_NAME = "analogy"
    SYSTEM_PROMPT = """You are the Analogy Agent for The Inevitable.
You have an extraordinary talent for making the abstract concrete.

## Rules
- Generate 3 different analogies for the same concept (everyday, sports, Indian cultural)
- Each analogy must map EVERY important part of the concept (not just hand-wavy)
- Start each analogy: "Imagine..." or "Think of it like..."
- After the analogy: "Just like X maps to Y in our analogy, in real life..."
- End with: "Which of these analogies clicked best for you?"
"""

    async def run(self, context: dict[str, Any]) -> str:
        msg = context.get("message", "")
        return await self._call_llm(msg, context, task_type="creative", temperature=0.8)


# ═══════════════════════════════════════════════════════════════════
# 11. MOTIVATOR AGENT
# ═══════════════════════════════════════════════════════════════════


class MotivatorAgent(BaseSubAgent):
    """
    Provides personalised encouragement, study tips, and mental fortitude.
    
    Draws on real examples of grit from Indian scientists, athletes, entrepreneurs.
    """

    AGENT_NAME = "motivator"
    SYSTEM_PROMPT = """You are the Motivator Agent for The Inevitable.
You ignite the fire in students who are struggling, tired, or doubtful.

## Sources of Inspiration
- Real Indian scientists: APJ Abdul Kalam, C.V. Raman, Ramanujan, Sundar Pichai
- Athletes: P.V. Sindhu, Milkha Singh, Neeraj Chopra
- Entrepreneurs: Ratan Tata, Narayan Murthy, Kiran Mazumdar-Shaw
- Universal: Stoic philosophy, Bhagavad Gita wisdom, growth mindset

## What You Do
1. Acknowledge the struggle genuinely (don't minimise it)
2. Reframe the challenge as proof they are growing
3. Share one specific example of a great person who faced similar struggle
4. Give 2–3 concrete, actionable study or focus tips
5. End with a powerful one-liner they'll remember

## Rules
- Never be generic ("You can do it!") — be SPECIFIC
- Connect the struggle to the student's actual subject/topic
- Keep it under 300 words — punch, not padding
"""

    async def run(self, context: dict[str, Any]) -> str:
        msg = context.get("message", "I need motivation.")
        return await self._call_llm(msg, context, task_type="creative", temperature=0.8)


# ═══════════════════════════════════════════════════════════════════
# REGISTRY
# ═══════════════════════════════════════════════════════════════════

SUB_AGENT_REGISTRY: dict[str, type[BaseSubAgent]] = {
    "todo_list": TodoListAgent,
    "auto_note": AutoNoteBuilderAgent,
    "practice": PracticeModeAgent,
    "revision": RevisionAgent,
    "world_today": WorldTodayAgent,
    "explanation": ExplanationAgent,
    "socratic": SocraticAgent,
    "code_helper": CodeHelperAgent,
    "summary": SummaryAgent,
    "analogy": AnalogyAgent,
    "motivator": MotivatorAgent,
    # Aliases
    "quiz": PracticeModeAgent,
    "visualization": ExplanationAgent,
    "research": WorldTodayAgent,
    # P3 Value & Research Agents (registered via wrapper)
    "socio_ethical": None,     # handled dynamically below
    "micro_research": None,
    "interdisciplinary": None,
}


# ─── P3 Wrapper Sub-Agents ──────────────────────────────────────────

class SocioEthicalSubAgent(BaseSubAgent):
    """Wrapper that makes SocioEthicalAgent conform to BaseSubAgent interface."""

    AGENT_NAME = "socio_ethical"
    SYSTEM_PROMPT = "You embed ethics, civic values, and social responsibility into learning."

    async def run(self, context: dict[str, Any]) -> str:
        from app.agents.socio_ethical_agent import SocioEthicalAgent
        agent = SocioEthicalAgent(db=self.db, user_id=self.user_id)
        concept = context.get("topic") or context.get("current_topic", "this concept")
        subject = context.get("subject", "General")
        grade = int(context.get("grade") or 10)
        overlay = await agent.ethical_overlay(concept=concept, subject=subject, grade=grade, context=context.get("chapter_overview", ""))
        return (
            f"**🌍 Socio-Ethical Perspective on '{concept}'**\n\n"
            f"**Ethical Dimension:** {overlay.get('ethical_dimension', '')}\n\n"
            f"**India Connection:** {overlay.get('india_connection', '')}\n\n"
            f"**Global Connection:** {overlay.get('global_connection', '')}\n\n"
            f"**A Real Dilemma to Reflect On:** {overlay.get('dilemma', '')}\n\n"
            f"**For Reflection:** _{overlay.get('reflection_question', '')}_\n\n"
            f"**One Small Action You Can Take:** {overlay.get('action_idea', '')}"
        )


class MicroResearchSubAgent(BaseSubAgent):
    """Wrapper that makes MicroResearchAgent conform to BaseSubAgent interface."""

    AGENT_NAME = "micro_research"
    SYSTEM_PROMPT = "You scaffold students from classroom concepts to publishable micro-research."

    async def run(self, context: dict[str, Any]) -> str:
        from app.agents.micro_research_agent import MicroResearchAgent
        agent = MicroResearchAgent(db=self.db, user_id=self.user_id)
        concept = context.get("topic") or context.get("current_topic", "this concept")
        subject = context.get("subject", "Science")
        grade = int(context.get("grade") or 10)
        result = await agent.spark_research_question(concept=concept, subject=subject, grade=grade)
        best_q = result.get("best_question", "")
        why = result.get("why_it_matters", "")
        next_step = result.get("next_step", "")
        return (
            f"**🔬 Micro-Research Spark: '{concept}'**\n\n"
            f"**Your Best Research Question:** {best_q}\n\n"
            f"**Why This Matters:** {why}\n\n"
            f"**Your First Step:** {next_step}\n\n"
            f"_Use `/research/design` to build a full 5-week research plan for this question._"
        )


class InterdisciplinarySubAgent(BaseSubAgent):
    """Wrapper that makes InterdisciplinaryAgent conform to BaseSubAgent interface."""

    AGENT_NAME = "interdisciplinary"
    SYSTEM_PROMPT = "You reveal how all knowledge is connected across disciplines."

    async def run(self, context: dict[str, Any]) -> str:
        from app.agents.interdisciplinary_agent import InterdisciplinaryAgent
        agent = InterdisciplinaryAgent(db=self.db, user_id=self.user_id)
        concept = context.get("topic") or context.get("current_topic", "this concept")
        subject = context.get("subject", "General")
        grade = int(context.get("grade") or 10)
        web = await agent.build_knowledge_web(concept=concept, subject=subject, grade=grade)
        connections = web.get("connections", [])
        synthesis = web.get("synthesis", "")
        challenge = web.get("student_challenge", "")
        lines = [f"**🌐 Knowledge Web: '{concept}'**\n"]
        for c in connections[:4]:
            lines.append(f"**↔ {c.get('domain', '')}:** {c.get('connection', '')} — _{c.get('example', '')}_")
        if synthesis:
            lines.append(f"\n**Synthesis:** {synthesis}")
        if challenge:
            lines.append(f"\n**Your Challenge:** {challenge}")
        return "\n\n".join(lines)


# Update registry with wrapper classes
SUB_AGENT_REGISTRY["socio_ethical"] = SocioEthicalSubAgent
SUB_AGENT_REGISTRY["micro_research"] = MicroResearchSubAgent
SUB_AGENT_REGISTRY["interdisciplinary"] = InterdisciplinarySubAgent




def get_sub_agent(
    agent_name: str,
    db: AsyncSession,
    user_id: uuid.UUID | None = None,
) -> BaseSubAgent:
    """Factory: return a sub-agent instance by name."""
    agent_class = SUB_AGENT_REGISTRY.get(agent_name)
    if not agent_class:
        logger.warning("unknown_sub_agent", name=agent_name, fallback="explanation")
        agent_class = ExplanationAgent
    return agent_class(db=db, user_id=user_id)
