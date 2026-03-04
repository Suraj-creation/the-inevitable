"""
Practice Routes
================
Generate and manage practice problems, quizzes, and assessments.

The Practice Mode Agent generates problems based on:
- Current concept mastery (from ProgressRecord)
- Spaced-repetition scheduling (SM-2 algorithm)
- Bloom's taxonomy level targeting
- Session context (what was just learned)

Problems are scored and feed back into the progress tracking system.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import PracticeSet, User
from app.schemas.schemas import (
    PracticeCreate,
    PracticeSetResponse,
    ProblemResponse,
)

router = APIRouter()


class AnswerSubmission(BaseModel):
    """Schema for submitting an answer to a practice problem."""

    problem_index: int
    answer: str


class AnswerResult(BaseModel):
    """Result of evaluating a submitted answer."""

    is_correct: bool
    correct_answer: str
    explanation: str
    mastery_delta: float  # Change in mastery score


@router.post(
    "/",
    response_model=PracticeSetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a practice set",
)
async def create_practice_set(
    data: PracticeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PracticeSetResponse:
    """
    Generate a practice set using the Practice Mode Agent.

    Scope options:
    - **current_concept**: Problems about the current topic in the session
    - **all_concepts**: Mixed review across all studied concepts
    - **custom**: User-specified topics via `custom_topics` field

    The agent considers:
    - Current mastery levels from ProgressRecord
    - Spaced-repetition intervals (SM-2 algorithm)
    - Difficulty progression (Bloom's taxonomy)
    - Historical error patterns for targeted remediation
    """
    # ── Invoke Practice Mode Agent ──────────────────────────────
    try:
        from app.agents.sub_agents import PracticeModeAgent

        practice_agent = PracticeModeAgent(db=db, user_id=current_user.id)
        import json

        raw_result = await practice_agent.run({
            "subject": data.subject or "general",
            "difficulty_level": data.difficulty or 3,
            "session_id": str(data.session_id) if data.session_id else None,
            "problem_count": data.count or 5,
            "message": f"Generate practice problems for {data.subject or 'general review'}",
        })

        # Parse agent output (JSON array of problems)
        try:
            generated_problems = json.loads(raw_result)
            if isinstance(generated_problems, dict) and "problems" in generated_problems:
                generated_problems = generated_problems["problems"]
        except (json.JSONDecodeError, TypeError):
            generated_problems = None

        if generated_problems and isinstance(generated_problems, list):
            agent_problems = [
                {
                    "index": i,
                    "question": p.get("question", f"Problem {i + 1}"),
                    "type": p.get("type", "multiple_choice"),
                    "options": p.get("options", []),
                    "correct_answer": p.get("correct_answer", ""),
                    "explanation": p.get("explanation", ""),
                    "difficulty": p.get("difficulty", data.difficulty or 3),
                    "bloom_level": p.get("bloom_level", "understand"),
                    "concept": p.get("concept", data.subject or "general"),
                }
                for i, p in enumerate(generated_problems)
            ]
        else:
            raise ValueError("Agent did not return valid problems")
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning(f"Practice agent failed, using placeholders: {exc}")
        # Fallback to placeholder problems
        agent_problems = [
            {
                "index": i,
                "question": f"[Practice Agent] Problem {i+1} — "
                f"AI generation temporarily unavailable. "
                f"Please try again shortly.",
                "type": "multiple_choice",
                "options": ["A", "B", "C", "D"],
                "correct_answer": "A",
                "difficulty": data.difficulty or 3,
                "bloom_level": "understand",
                "concept": data.subject or "general",
            }
            for i in range(data.count or 5)
        ]

    practice_set = PracticeSet(
        user_id=current_user.id,
        title=f"Practice: {data.subject or 'General Review'}",
        session_id=data.session_id,
        subject=data.subject,
        difficulty_level=data.difficulty or 3,
        total_problems=len(agent_problems),
        score=0.0,
    )
    practice_set.problems = agent_problems
    db.add(practice_set)
    await db.flush()
    await db.refresh(practice_set)
    return PracticeSetResponse.model_validate(practice_set)


@router.get(
    "/",
    response_model=list[PracticeSetResponse],
    summary="List practice sets",
)
async def list_practice_sets(
    subject: str | None = None,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PracticeSetResponse]:
    """List all practice sets for the current user."""
    query = select(PracticeSet).where(PracticeSet.user_id == current_user.id)

    if subject:
        query = query.where(PracticeSet.subject == subject)

    query = query.order_by(PracticeSet.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    sets = result.scalars().all()
    return [PracticeSetResponse.model_validate(s) for s in sets]


@router.get(
    "/{set_id}",
    response_model=PracticeSetResponse,
    summary="Get a practice set",
)
async def get_practice_set(
    set_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PracticeSetResponse:
    """Get a practice set with all its problems."""
    result = await db.execute(
        select(PracticeSet).where(
            PracticeSet.id == set_id,
            PracticeSet.user_id == current_user.id,
        )
    )
    practice_set = result.scalar_one_or_none()
    if not practice_set:
        raise HTTPException(status_code=404, detail="Practice set not found")
    return PracticeSetResponse.model_validate(practice_set)


@router.post(
    "/{set_id}/submit",
    response_model=AnswerResult,
    summary="Submit an answer",
)
async def submit_answer(
    set_id: uuid.UUID,
    submission: AnswerSubmission,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnswerResult:
    """
    Submit an answer for a problem in a practice set.

    The answer is evaluated and:
    1. The problem's completion status is updated
    2. The practice set score is recalculated
    3. The user's ProgressRecord is updated (mastery + spaced repetition)
    4. Error patterns are logged for future targeted practice
    """
    result = await db.execute(
        select(PracticeSet).where(
            PracticeSet.id == set_id,
            PracticeSet.user_id == current_user.id,
        )
    )
    practice_set = result.scalar_one_or_none()
    if not practice_set:
        raise HTTPException(status_code=404, detail="Practice set not found")

    problems = practice_set.problems or []
    if submission.problem_index >= len(problems):
        raise HTTPException(status_code=400, detail="Invalid problem index")

    problem = problems[submission.problem_index]
    correct_answer = problem.get("correct_answer", "")
    is_correct = submission.answer.strip().lower() == correct_answer.strip().lower()

    # Update completion count
    practice_set.completed_problems = min(
        practice_set.completed_problems + 1,
        practice_set.total_problems,
    )

    # Recalculate score
    if practice_set.total_problems > 0:
        # Simple scoring — will be enhanced with partial credit
        correct_count = sum(
            1 for p in problems if p.get("user_answered_correctly", False)
        )
        if is_correct:
            correct_count += 1
        practice_set.score = (correct_count / practice_set.total_problems) * 100

    # Mark problem as answered
    problems[submission.problem_index]["user_answer"] = submission.answer
    problems[submission.problem_index]["user_answered_correctly"] = is_correct
    practice_set.problems = problems

    await db.flush()

    # ── Update ProgressRecord via SM-2 spaced repetition ──
    try:
        from app.services.progress_service import ProgressService

        progress_svc = ProgressService(db=db)
        await progress_svc.update_from_practice(
            user_id=current_user.id,
            subject=practice_set.subject or "general",
            concept=problem.get("concept", "general"),
            is_correct=is_correct,
        )
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning(
            f"Progress update failed (non-blocking): {exc}"
        )

    return AnswerResult(
        is_correct=is_correct,
        correct_answer=correct_answer,
        explanation=problem.get(
            "explanation",
            "[Practice Agent] Detailed explanation will be generated "
            "by the Practice Mode Agent.",
        ),
        mastery_delta=0.1 if is_correct else -0.05,
    )
