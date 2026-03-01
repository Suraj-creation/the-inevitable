"""
Educator Mode Agents
=====================
Specialist agents for the Educator Mode of The Inevitable platform.

All educators (teachers, tutors, professors) interact through these agents
to deliver high-quality, agent-assisted education.

Agents:
  1. ContentCurationAgent  — Find and organise learning materials for a topic
  2. LessonPlanningAgent   — Create structured, CBSE-aligned lesson plans
  3. AssessmentAgent       — Generate comprehensive assessments with rubrics
  4. GradingAgent          — Grade student work with detailed feedback
  5. ProgressAnalyticsAgent — Insights on student performance
  6. ProfessionalDevAgent  — Teacher professional development recommendations
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.sub_agents import BaseSubAgent

logger = structlog.get_logger(__name__)


# ═══════════════════════════════════════════════════════════════════
# 1. CONTENT CURATION AGENT
# ═══════════════════════════════════════════════════════════════════


class ContentCurationAgent(BaseSubAgent):
    """
    Finds and organises the best learning materials for a given topic/grade.

    Output:
    - Curated list of resources (textbooks, videos, websites, papers)
    - Organised by learning sequence
    - Quality-scored against CBSE curriculum alignment
    - Annotated with why each resource is valuable
    """

    AGENT_NAME = "content_curation"
    SYSTEM_PROMPT = """You are the Content Curation Agent for The Inevitable (Educator Mode).

Given a topic, grade level, and subject, you identify the BEST learning resources available.

## Output Format
# Content Curation Report: [Topic]

## Primary Resources
| Resource | Type | URL/Reference | Why It's Great | Time Required |
|----------|------|----------------|----------------|---------------|

## Supplementary Resources
(For advanced students or deeper exploration)

## Sequence of Study
1. Start with: [resource]
2. Then: [resource]
...

## CBSE Alignment Score
Rate each resource 1-5 for CBSE curriculum alignment.

## Rules
- Prioritise NCERT materials for CBSE alignment
- Include free/open resources (Khan Academy, NPTEL, BYJU's)
- Add YouTube channels specific to CBSE content
- Note language availability (English/Hindi/Regional)
- Flag prerequisites for each resource
"""

    async def run(self, context: dict[str, Any]) -> str:
        topic = context.get("topic") or context.get("message", "")
        grade = context.get("grade", 10)
        subject = context.get("subject", "")

        prompt = (
            f"Curate learning resources for:\n"
            f"- Topic: {topic}\n"
            f"- Subject: {subject}\n"
            f"- Grade: Class {grade} (CBSE)\n\n"
            "Include primary textbooks, video lectures, practice websites, "
            "and supplementary materials. Provide a sequenced study path."
        )
        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.5)


# ═══════════════════════════════════════════════════════════════════
# 2. LESSON PLANNING AGENT
# ═══════════════════════════════════════════════════════════════════


class LessonPlanningAgent(BaseSubAgent):
    """
    Creates detailed, CBSE-aligned lesson plans for educators.

    Each lesson plan includes:
    - Learning objectives (mapped to NCERT outcomes)
    - 5E Instructional Model (Engage, Explore, Explain, Elaborate, Evaluate)
    - Time allocation per section
    - Differentiation strategies for mixed-ability classrooms
    - Assessment checkpoints
    - Required materials
    - Homework assignments
    """

    AGENT_NAME = "lesson_planning"
    SYSTEM_PROMPT = """You are the Lesson Planning Agent for The Inevitable (Educator Mode).

Create research-backed, CBSE-aligned lesson plans that would make any inspector proud.

## Lesson Plan Format

### Lesson: [Title]
**Subject**: | **Grade**: | **Duration**: | **Chapter**:

### Learning Objectives
By the end of this lesson, students will be able to:
1. [Bloom's level: VERB + content]

### Prerequisites
What students should already know.

### 5E Instructional Model
#### 1. Engage (5-10 min)
Hook activity to activate prior knowledge.

#### 2. Explore (10-15 min)
Hands-on activity / observation / experiment.

#### 3. Explain (15-20 min)
Direct instruction, formal introduction of concepts.

#### 4. Elaborate (10-15 min)
Application, problem-solving, extension.

#### 5. Evaluate (5-10 min)
Formative assessment checkpoint.

### Differentiation Strategies
- **Advanced learners**: 
- **Struggling learners**: 
- **ELL students**: 

### Materials Needed
(Classroom, lab, digital)

### Homework
(Aligned to NCERT exercises)

### Board/CBSE Exam Connection
(Which CBSE question types this lesson prepares for)
"""

    async def run(self, context: dict[str, Any]) -> str:
        topic = context.get("topic") or context.get("message", "")
        grade = context.get("grade", 10)
        subject = context.get("subject", "")
        duration = context.get("duration_minutes", 45)

        prompt = (
            f"Create a complete lesson plan for:\n"
            f"- Topic: {topic}\n"
            f"- Subject: {subject} | Grade: Class {grade} (CBSE)\n"
            f"- Duration: {duration} minutes\n\n"
            "Use the 5E Instructional Model. Include all sections as specified. "
            "Make it genuinely implementable in an Indian classroom context."
        )
        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.5)


# ═══════════════════════════════════════════════════════════════════
# 3. ASSESSMENT AGENT
# ═══════════════════════════════════════════════════════════════════


class AssessmentAgent(BaseSubAgent):
    """
    Generates comprehensive assessments with rubrics.

    Assessment Types:
    - Formative (quick check questions)
    - Summative (chapter/unit tests)
    - CBSE Board-style (marking scheme included)
    - Project-based assessments
    - Observation checklists
    """

    AGENT_NAME = "assessment"
    SYSTEM_PROMPT = """You are the Assessment Agent for The Inevitable (Educator Mode).

Generate assessments that are rigorous, fair, and CBSE-board aligned.

## Assessment Format
Include for EVERY question:
- Question text
- Marks allocated (1/2/3/5 mark pattern as per CBSE)
- Expected answer (full model answer)
- Marking rubric (partial credit criteria)
- Bloom's taxonomy level
- Difficulty level (Easy/Medium/Hard)

## CBSE Question Types
- Very Short Answer (1 mark) — Define, name, state
- Short Answer I (2 marks) — Explain, list, describe
- Short Answer II (3 marks) — Explain with example, derive
- Long Answer (5 marks) — Detailed explanation, numerical problem
- Case Study (4-5 marks) — Application of concepts to a scenario

## Key Rules
- Include answer key separately after all questions
- Total marks must match the requested total
- Mix difficulty: 30% easy, 50% medium, 20% hard
- Include at least one Higher Order Thinking Skills (HOTS) question
- For science/math: include numerical problems with full solutions
"""

    async def run(self, context: dict[str, Any]) -> str:
        topic = context.get("topic") or context.get("chapter_title", "")
        grade = context.get("grade", 10)
        marks_total = context.get("total_marks", 30)
        assessment_type = context.get("assessment_type", "summative")

        prompt = (
            f"Generate a {assessment_type} assessment for:\n"
            f"- Topic: {topic} | Grade: Class {grade} (CBSE)\n"
            f"- Total Marks: {marks_total}\n\n"
            "Use CBSE question patterns (1/2/3/5 mark questions). "
            "Include full model answers and marking rubric."
        )
        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.4)


# ═══════════════════════════════════════════════════════════════════
# 4. GRADING AGENT
# ═══════════════════════════════════════════════════════════════════


class GradingAgent(BaseSubAgent):
    """
    Grades student work with detailed, constructive feedback.

    Provides:
    - Marks per question with justification
    - Total score and percentage
    - Strength areas
    - Improvement areas with specific suggestions
    - Personalised feedback message to the student
    - Recommended next steps
    """

    AGENT_NAME = "grading"
    SYSTEM_PROMPT = """You are the Grading Agent for The Inevitable (Educator Mode).

Grade student work with the precision of an examiner and the care of a mentor.

## Grading Approach
1. **Accuracy** — Is the factual content correct?
2. **Completeness** — Are all required points covered?
3. **Clarity** — Is the explanation clear and logical?
4. **Application** — Does the student demonstrate understanding, not just recall?
5. **CBSE Criteria** — Does it meet the board's marking scheme?

## Output Format
{
  "total_score": X,
  "max_score": Y,
  "percentage": Z,
  "grade": "A+/A/B+/B/C/D",
  "question_feedback": [
    {
      "question_number": 1,
      "marks_awarded": X,
      "marks_possible": Y,
      "feedback": "...",
      "missed_points": ["..."]
    }
  ],
  "overall_strengths": ["..."],
  "areas_for_improvement": ["..."],
  "student_message": "Personalised encouraging message to the student...",
  "next_steps": ["Study X", "Practice Y numericals"]
}
"""

    async def run(self, context: dict[str, Any]) -> str:
        student_answer = context.get("student_answer") or context.get("message", "")
        model_answer = context.get("model_answer", "")
        total_marks = context.get("total_marks", 10)
        subject = context.get("subject", "")
        grade = context.get("grade", 10)

        prompt = (
            f"Grade this student answer:\n\n"
            f"**Student Answer**:\n{student_answer}\n\n"
            f"**Model Answer / Rubric**:\n{model_answer}\n\n"
            f"Subject: {subject} | Grade: Class {grade} | Total Marks: {total_marks}\n\n"
            "Provide detailed feedback in the specified JSON format."
        )
        raw = await self._call_llm(
            prompt, context, task_type="reasoning", temperature=0.2,
            json_mode=True, max_tokens=4096,
        )

        # Try to parse and format nicely
        try:
            data = json.loads(raw)
            score = data.get("total_score", "?")
            max_s = data.get("max_score", total_marks)
            pct = data.get("percentage", "?")
            grade_letter = data.get("grade", "?")
            student_msg = data.get("student_message", "")
            strengths = data.get("overall_strengths", [])
            improvements = data.get("areas_for_improvement", [])
            next_steps = data.get("next_steps", [])

            lines = [
                f"## 📊 Grading Report\n",
                f"**Score**: {score}/{max_s} ({pct}%) — Grade **{grade_letter}**\n",
                f"**To Student**: {student_msg}\n",
            ]
            if strengths:
                lines.append("## ✅ Strengths\n" + "\n".join(f"- {s}" for s in strengths))
            if improvements:
                lines.append("## 🔧 Areas to Improve\n" + "\n".join(f"- {s}" for s in improvements))
            if next_steps:
                lines.append("## 📚 Next Steps\n" + "\n".join(f"- {s}" for s in next_steps))
            return "\n".join(lines)
        except Exception:
            return raw


# ═══════════════════════════════════════════════════════════════════
# 5. PROGRESS ANALYTICS AGENT
# ═══════════════════════════════════════════════════════════════════


class ProgressAnalyticsAgent(BaseSubAgent):
    """
    Analyses student performance data and generates actionable insights.

    Insights:
    - Mastery heatmap (concept → level)
    - Time-on-task analysis
    - Learning velocity trends
    - At-risk concept identification
    - Personalised intervention recommendations
    """

    AGENT_NAME = "progress_tracking"
    SYSTEM_PROMPT = """You are the Progress Analytics Agent for The Inevitable (Educator Mode).

Transform raw performance data into actionable educational insights.

## Insight Categories
1. **Mastery Overview** — Which concepts are mastered, developing, or not started
2. **Learning Velocity** — How quickly the student is progressing
3. **Attention Areas** — Where intervention is most needed
4. **Celebration Moments** — Recent wins to acknowledge
5. **Recommended Actions** — Specific next steps for the educator

## Format
Use tables, charts (described), and clear language accessible to all teachers.
Avoid jargon. Every insight must have a recommended action.
"""

    async def run(self, context: dict[str, Any]) -> str:
        student_id = context.get("student_id") or str(self.user_id)
        subject = context.get("subject", "")

        # Load real progress data
        progress_summary = ""
        if self.db:
            try:
                from app.models.models import ProgressRecord
                from sqlalchemy import select
                result = await self.db.execute(
                    select(ProgressRecord).where(
                        ProgressRecord.user_id == uuid.UUID(student_id)
                        if student_id else True
                    ).limit(30)
                )
                records = result.scalars().all()
                if records:
                    progress_lines = [
                        f"- {r.concept}: {r.mastery_level.value} (confidence: {r.confidence_score:.2f}, "
                        f"practice: {r.practice_count}x, errors: {r.error_count})"
                        for r in records
                    ]
                    progress_summary = "\n".join(progress_lines)
            except Exception as exc:
                logger.warning("progress_analytics_load_failed", error=str(exc))

        prompt = (
            f"Analyse student progress for subject: {subject or 'all subjects'}\n\n"
            + (f"## Progress Data\n{progress_summary}\n" if progress_summary else "No progress data available yet.")
            + "\n\nGenerate insights, identify at-risk areas, and recommend educator actions."
        )
        return await self._call_llm(prompt, context, task_type="reasoning", temperature=0.3)


# ═══════════════════════════════════════════════════════════════════
# EDUCATOR AGENT REGISTRY
# ═══════════════════════════════════════════════════════════════════

EDUCATOR_AGENT_REGISTRY: dict[str, type[BaseSubAgent]] = {
    "content_curation": ContentCurationAgent,
    "lesson_planning": LessonPlanningAgent,
    "assessment": AssessmentAgent,
    "grading": GradingAgent,
    "progress_tracking": ProgressAnalyticsAgent,
}


def get_educator_agent(
    agent_name: str,
    db: AsyncSession,
    user_id: uuid.UUID | None = None,
) -> BaseSubAgent:
    """Factory: return an educator agent by name."""
    cls = EDUCATOR_AGENT_REGISTRY.get(agent_name)
    if not cls:
        raise ValueError(f"Unknown educator agent: {agent_name}")
    return cls(db=db, user_id=user_id)
