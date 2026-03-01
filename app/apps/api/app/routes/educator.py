"""
Educator Mode API Routes
==========================
REST endpoints for the Educator Mode of The Inevitable.

All routes require authentication + educator/admin role.

Endpoints:
  POST /educator/lesson-plan          — Generate a lesson plan
  POST /educator/curate               — Curate learning materials
  POST /educator/assessment           — Generate an assessment
  POST /educator/grade                — Grade student work
  GET  /educator/analytics/{user_id}  — Student progress analytics
  POST /educator/memory-assignment    — Generate memory assignment
  GET  /educator/dashboard            — Educator dashboard overview
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.routes.auth import get_current_user

router = APIRouter(prefix="/educator", tags=["educator"])


# ── Request / Response Models ─────────────────────────────────────


class LessonPlanRequest(BaseModel):
    topic: str
    subject: str
    grade: int
    duration_minutes: int = 45
    additional_context: str | None = None


class ContentCurationRequest(BaseModel):
    topic: str
    subject: str
    grade: int


class AssessmentRequest(BaseModel):
    topic: str
    subject: str
    grade: int
    total_marks: int = 30
    assessment_type: str = "summative"


class GradingRequest(BaseModel):
    student_answer: str
    model_answer: str | None = None
    subject: str
    grade: int
    total_marks: int = 10
    question_context: str | None = None


class MemoryAssignmentRequest(BaseModel):
    subject: str
    concepts: list[str] = []
    mode: str = "daily_assignment"  # daily_assignment | recall_test | memory_palace


# ── Route Handlers ────────────────────────────────────────────────


@router.post("/lesson-plan")
async def generate_lesson_plan(
    req: LessonPlanRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Generate a detailed, CBSE-aligned lesson plan using the LessonPlanningAgent."""
    if current_user.role not in ("educator", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only educators can access this route.",
        )

    from app.agents.educator_agents import LessonPlanningAgent

    agent = LessonPlanningAgent(db=db, user_id=current_user.id)
    context: dict[str, Any] = {
        "topic": req.topic,
        "subject": req.subject,
        "grade": req.grade,
        "duration_minutes": req.duration_minutes,
        "message": req.topic,
    }
    if req.additional_context:
        context["chapter_overview"] = req.additional_context

    result = await agent.run(context)
    return {"lesson_plan": result, "topic": req.topic, "grade": req.grade}


@router.post("/curate")
async def curate_content(
    req: ContentCurationRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Curate the best learning materials for a topic."""
    if current_user.role not in ("educator", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Educators only.")

    from app.agents.educator_agents import ContentCurationAgent

    agent = ContentCurationAgent(db=db, user_id=current_user.id)
    result = await agent.run({
        "topic": req.topic, "subject": req.subject, "grade": req.grade, "message": req.topic,
    })
    return {"curation": result}


@router.post("/assessment")
async def generate_assessment(
    req: AssessmentRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Generate a CBSE-aligned assessment with rubric."""
    if current_user.role not in ("educator", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Educators only.")

    from app.agents.educator_agents import AssessmentAgent

    agent = AssessmentAgent(db=db, user_id=current_user.id)
    result = await agent.run({
        "topic": req.topic,
        "subject": req.subject,
        "grade": req.grade,
        "total_marks": req.total_marks,
        "assessment_type": req.assessment_type,
        "message": req.topic,
    })
    return {"assessment": result, "total_marks": req.total_marks}


@router.post("/grade")
async def grade_submission(
    req: GradingRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Grade a student submission with detailed feedback."""
    if current_user.role not in ("educator", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Educators only.")

    from app.agents.educator_agents import GradingAgent

    agent = GradingAgent(db=db, user_id=current_user.id)
    result = await agent.run({
        "student_answer": req.student_answer,
        "model_answer": req.model_answer or "",
        "subject": req.subject,
        "grade": req.grade,
        "total_marks": req.total_marks,
        "message": req.student_answer,
    })
    return {"grading_report": result}


@router.get("/analytics/{student_id}")
async def get_student_analytics(
    student_id: uuid.UUID,
    subject: str | None = None,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Get progress analytics for a student."""
    if current_user.role not in ("educator", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Educators only.")

    from app.agents.educator_agents import ProgressAnalyticsAgent

    agent = ProgressAnalyticsAgent(db=db, user_id=student_id)
    result = await agent.run({
        "student_id": str(student_id),
        "subject": subject or "",
        "message": f"Analyse progress for subject: {subject or 'all'}",
    })
    return {"analytics": result, "student_id": str(student_id)}


@router.post("/memory-assignment")
async def create_memory_assignment(
    req: MemoryAssignmentRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Generate a memory assignment or recall test."""
    # Both educators and students can access this
    from app.agents.memory_enhancement_agent import MemoryEnhancementAgent

    agent = MemoryEnhancementAgent(db=db, user_id=current_user.id)
    result = await agent.run({
        "subject": req.subject,
        "concepts": req.concepts,
        "memory_mode": req.mode,
        "message": f"Memory {req.mode} for {req.subject}",
    })
    return {"memory_content": result, "mode": req.mode}


@router.get("/dashboard")
async def educator_dashboard(
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Educator dashboard with summary statistics."""
    if current_user.role not in ("educator", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Educators only.")

    # Return basic dashboard info (can be expanded with real queries)
    return {
        "educator": {
            "id": str(current_user.id),
            "name": current_user.full_name,
            "role": current_user.role,
        },
        "available_agents": [
            "lesson_planning", "content_curation", "assessment", "grading", "progress_tracking"
        ],
        "quick_actions": [
            {"label": "Create Lesson Plan", "route": "POST /educator/lesson-plan"},
            {"label": "Generate Assessment", "route": "POST /educator/assessment"},
            {"label": "Grade Submission", "route": "POST /educator/grade"},
            {"label": "View Student Analytics", "route": "GET /educator/analytics/{student_id}"},
        ],
    }
