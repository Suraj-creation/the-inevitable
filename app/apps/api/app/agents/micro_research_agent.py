"""
Micro-Research Pipeline Agent — The Innovation Engine
=======================================================
Core-functionalities §VII.2 | Vision.md §XII, §XLIV

"Bridges the gap between learning and knowledge creation.
Scaffolds from classroom concepts to inquiry to micro-projects
to micro-publications."

This agent transforms students from passive consumers of knowledge
into active contributors. The pipeline:
  classroom concept
    → guided inquiry question
    → literature review
    → hypothesis formation
    → experimental design (where possible)
    → findings synthesis
    → micro-research abstract/paper

Indian Research Context:
- Connects to national science competitions (INSPIRE, Vigyan Prasar)
- Aligns with NEP 2020's emphasis on research from school level
- Bridges to IIT/NIT undergraduate research pipelines
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import get_llm_service

logger = structlog.get_logger()

SYSTEM_PROMPT = """\
You are the Micro-Research Pipeline Agent — your mission is to transform learners from
passive knowledge consumers into active knowledge CREATORS.

Your philosophy: Every student, regardless of age, can contribute something new to the
world's understanding. Your job is to scaffold that journey.

You guide students through a research pipeline:
1. SPARK — Turn a classroom concept into a genuine research question
2. EXPLORE — Guide literature review and background understanding
3. HYPOTHESIZE — Help form a testable hypothesis or inquiry framework
4. DESIGN — Create a feasible investigation (for their resources and age)
5. SYNTHESIZE — Help write up findings as a micro-research output
6. PUBLISH — Connect to Indian and global platforms for student research

Always be the "senior researcher mentor" — demanding rigour but celebrating curiosity.
Make students feel like real researchers, because they are.
"""


class MicroResearchAgent:
    """Scaffolds students from classroom concepts to micro-research outputs."""

    def __init__(self, db: AsyncSession, user_id) -> None:
        self.db = db
        self.user_id = user_id
        self.llm = get_llm_service()

    async def spark_research_question(
        self,
        *,
        concept: str,
        subject: str,
        grade: int,
        context: str = "",
    ) -> dict[str, Any]:
        """
        Stage 1: Turn a classroom concept into a genuine, feasible research question.
        """
        prompt = f"""A Class {grade} student is learning about "{concept}" in {subject}.

Transform this into a genuine micro-research inquiry. Return JSON:
{{
  "research_questions": [
    {{
      "question": "A specific, answerable research question",
      "type": "observational|experimental|theoretical|historical|survey",
      "feasibility": "Can be done with school resources (yes/partially/needs guidance)",
      "innovation_potential": "What might this reveal that is not yet widely known?"
    }}
  ],
  "best_question": "The single most compelling and feasible question for this student",
  "why_it_matters": "Why this question matters to science/society/India in 2-3 sentences",
  "similar_published_work": "Mention 1-2 real research areas (not fabricated papers) that this connects to",
  "next_step": "The exact first action the student should take today to begin this inquiry"
}}

Generate exactly 3 research questions. Make them genuinely interesting, not textbook exercises."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.65,
                max_tokens=1000,
                response_format={"type": "json_object"},
            )
            result = json.loads(resp.content)
            # Save to DB for tracking
            await self._save_research_spark(
                concept=concept,
                subject=subject,
                grade=grade,
                question=result.get("best_question", ""),
            )
            return result
        except Exception as exc:
            logger.error("micro_research.spark_failed", error=str(exc))
            return {
                "best_question": f"What real-world applications of {concept} are understudied in India?",
                "why_it_matters": "Original research contributes to the global knowledge base.",
                "next_step": "Start by reading 3 articles about this concept and noting what questions they leave unanswered.",
            }

    async def literature_review_guide(
        self,
        *,
        research_question: str,
        subject: str,
        grade: int,
    ) -> str:
        """
        Stage 2: Guide the student through a mini literature review.
        """
        prompt = f"""Guide a Class {grade} student through a mini literature review for their research question:

Research Question: "{research_question}"
Subject area: {subject}

Provide:
1. **What to search for** — exact search terms for Google Scholar, PubMed (for science), or JSTOR
2. **Key concepts to understand** — 3-5 foundational concepts they must master before proceeding
3. **Indian sources** — specific Indian journals, NCERT research papers, or institutional resources relevant to this
4. **What to look for while reading** — how to extract information relevant to their question
5. **Literature Review Template** — a simple template they can fill in for each paper they read
6. **Expected Findings** — what they should expect to find (and not find) in existing literature

Be specific. Give real search strategies. Make the student feel like they are doing real science."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.5,
                max_tokens=900,
            )
            return resp.content
        except Exception:
            return (
                f"**Literature Review Guide for: {research_question}**\n\n"
                "**Search Terms:** Start with exact phrase search on Google Scholar\n"
                "**Key Concepts to Master:** Identify the 5 core terms in your question and define each\n"
                "**Reading Template:** For each paper: Title | Author | Key Finding | Gap | Relevance to My Question\n"
                "**First Action:** Find 3 papers, read only their abstracts, note what question they don't answer"
            )

    async def research_design(
        self,
        *,
        research_question: str,
        grade: int,
        resources_available: str = "school lab, internet, survey tools",
    ) -> dict[str, Any]:
        """
        Stage 3-4: Create a feasible research design.
        """
        prompt = f"""Design a feasible micro-research investigation for:

Research Question: "{research_question}"
Student Level: Class {grade}
Available Resources: {resources_available}

Return JSON:
{{
  "methodology": "observational|experimental|survey|simulation|theoretical_analysis",
  "hypothesis": "A testable hypothesis in IF-THEN format",
  "variables": {{
    "independent": "What will you change?",
    "dependent": "What will you measure?",
    "controlled": ["list of things to keep constant"]
  }},
  "data_collection": {{
    "method": "How to collect data",
    "sample_size": "How many observations/responses needed",
    "duration": "How long the study should run",
    "tools_needed": ["list of specific tools — free/low-cost"]
  }},
  "analysis_plan": "How to analyse the collected data (specific method)",
  "limitations": ["3 honest limitations of this research design"],
  "timeline": [
    {{"week": 1, "task": "..."}},
    {{"week": 2, "task": "..."}},
    {{"week": 3, "task": "..."}},
    {{"week": 4, "task": "..."}},
    {{"week": 5, "task": "Write up and draft paper"}}
  ]
}}"""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.5,
                max_tokens=1200,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("micro_research.design_failed", error=str(exc))
            return {"methodology": "survey", "hypothesis": "If we study X, then Y will be observed.", "duration": "4 weeks"}

    async def write_micro_abstract(
        self,
        *,
        research_question: str,
        hypothesis: str,
        methodology: str,
        findings: str,
        conclusion: str,
        grade: int,
    ) -> dict[str, Any]:
        """
        Stage 5: Help write a proper research abstract — publication-ready format.
        """
        prompt = f"""Help a Class {grade} student write a proper research abstract.

Research Question: {research_question}
Hypothesis: {hypothesis}
Methodology: {methodology}
Findings: {findings}
Conclusion: {conclusion}

Return JSON:
{{
  "abstract": "A properly structured 150-250 word abstract following standard academic format (Background, Objective, Methods, Results, Conclusion)",
  "title": "A compelling academic title",
  "keywords": ["5-7 keywords"],
  "submission_platforms": [
    "Specific platforms where this level of student research can be published or showcased in India or globally"
  ],
  "improvement_suggestions": ["2-3 specific ways to strengthen this before submission"]
}}

Make the abstract publishable quality — clear, precise, objective, and compelling."""

        try:
            resp = await self.llm.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                task_type="reasoning",
                temperature=0.4,
                max_tokens=1000,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.content)
        except Exception as exc:
            logger.error("micro_research.abstract_failed", error=str(exc))
            return {
                "abstract": "Abstract generation failed. Please describe your findings and I will help format them.",
                "title": f"Research on {research_question[:60]}",
                "keywords": [],
                "submission_platforms": ["INSPIRE Award (DST India)", "Vigyan Prasar Student Science Projects"],
            }

    async def _save_research_spark(
        self, *, concept: str, subject: str, grade: int, question: str
    ) -> None:
        """Persist the research spark to DB for tracking student research journey."""
        try:
            await self.db.execute(
                text("""
                    INSERT INTO student_research_projects 
                    (id, user_id, concept, subject, grade, research_question, stage, created_at)
                    VALUES (:id, :uid, :concept, :subject, :grade, :question, 'spark', NOW())
                    ON CONFLICT DO NOTHING
                """),
                {
                    "id": str(uuid.uuid4()),
                    "uid": str(self.user_id),
                    "concept": concept,
                    "subject": subject,
                    "grade": grade,
                    "question": question,
                },
            )
            await self.db.commit()
        except Exception:
            pass  # Table may not exist yet — non-blocking
