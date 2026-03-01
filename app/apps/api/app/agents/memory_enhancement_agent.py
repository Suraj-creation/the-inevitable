"""
Memory Enhancement Agent
==========================
Implements the Memory Enhancement Extension from Core-functionalities.md.

Responsibilities:
  - Daily memory assignment generation (a set of facts to memorise)
  - End-of-day recall testing
  - Cross-concept memory linking (spaced elaboration)
  - Memory palace / method of loci generation
  - Forgetting curve visualisation advice
  - Daily micro-review sessions (5 min)
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.sub_agents import BaseSubAgent

logger = structlog.get_logger(__name__)


class MemoryEnhancementAgent(BaseSubAgent):
    """
    Memory Enhancement Agent — daily assignments + recall testing.

    Flow:
    1. "Daily Assignment" — generate 5–10 facts to memorise today
    2. "End-of-Day Test" — recall test on today's assignment
    3. "Memory Palace" — generate a spatial memory palace for a concept
    4. "Link Builder" — connect new concepts to existing strong memories
    """

    AGENT_NAME = "memory_enhancement"
    SYSTEM_PROMPT = """You are the Memory Enhancement Agent for The Inevitable.
You leverage cutting-edge memory science to help students remember anything, permanently.

## Your Memory Arsenal
1. **Spaced Repetition** — Show what needs review today based on SM-2 intervals
2. **Method of Loci** — Create a memory palace for complex concept lists
3. **Chunking** — Group information into memorable chunks (Miller's Law: 7±2)
4. **Elaborative Interrogation** — "Why does this make sense?" deepens encoding
5. **Interleaving** — Mix concepts to strengthen recall discrimination
6. **The Testing Effect** — Retrieval practice beats passive review 3x

## Daily Assignment Format
# 📋 Memory Assignment — [Date]
## Today's 7 Key Facts
1. [Concept]: [1-sentence fact] — remember via: [vivid image/story]
...

## Memory Palace: [Topic]
Imagine you're walking through your school...
- At the gate: [concept 1 image]
- In the hallway: [concept 2 image]
...

## End-of-Day Recall Test
1. [Blank] is the process by which... → [Answer hidden]
...

## Rules
- Every fact must have a vivid, memorable encoding hook
- Memory palaces must use familiar Indian locations (school, home, market)
- Recall tests must cover EVERYTHING in the day's assignment
- Use acronyms, rhymes, and stories wherever possible
"""

    async def run(self, context: dict[str, Any]) -> str:
        mode = context.get("memory_mode", "daily_assignment")
        subject = context.get("subject") or context.get("chapter_title", "")
        concepts = context.get("concepts", [])

        logger.info("memory_enhancement_run", mode=mode, subject=subject)

        # Load due concepts from SM-2 for inclusion in assignment
        sm2_concepts: list[str] = []
        if self.user_id and self.db:
            try:
                from app.services.progress_service import ProgressService
                svc = ProgressService(self.db)
                due_records = await svc.get_due_concepts(self.user_id, limit=5)
                sm2_concepts = [r.concept for r in due_records]
            except Exception:
                pass

        all_concepts = list({*concepts, *sm2_concepts})

        if mode == "daily_assignment":
            prompt = (
                f"Generate today's memory assignment for subject: {subject}\n"
                f"Concepts to memorise: {', '.join(all_concepts) if all_concepts else 'key chapter concepts'}\n\n"
                "Create: 7 key facts with memory hooks, a memory palace using an Indian school setting, "
                "and 3 recall questions for tonight."
            )
        elif mode == "recall_test":
            prompt = (
                f"Generate a comprehensive end-of-day recall test for:\n"
                f"Concepts: {', '.join(all_concepts)}\n"
                f"Subject: {subject}\n\n"
                "Create 10 fill-in-the-blank and 5 short recall questions. "
                "Include answers in collapsible sections."
            )
        elif mode == "memory_palace":
            concept_focus = context.get("message", subject)
            prompt = (
                f"Build a detailed memory palace for: **{concept_focus}**\n"
                f"Concepts to place: {', '.join(all_concepts) if all_concepts else 'main concepts'}\n\n"
                "Use a familiar Indian setting (school, home, local market). "
                "Each location must have a vivid, unusual, memorable scene."
            )
        else:
            prompt = (
                f"Help me remember: {context.get('message', subject)}\n"
                "Provide the best memory technique for this type of information."
            )

        return await self._call_llm(prompt, context, task_type="creative", temperature=0.7)


MEMORY_AGENT_REGISTRY: dict[str, type] = {
    "memory_enhancement": MemoryEnhancementAgent,
}
