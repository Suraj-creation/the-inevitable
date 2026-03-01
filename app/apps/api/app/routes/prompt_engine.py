"""
Prompt Engine Route
=====================
Context-aware, agentic prompt generation endpoint.

The Prompt Engine is a standalone service that generates optimally-crafted
prompts for any domain using the student's full context (learner state,
memory, chapter, mastery levels), making every interaction precisely targeted.

Endpoints:
  POST /prompt-engine/generate   — Generate an optimised agent prompt
  POST /prompt-engine/dsp        — Build a DSP system prompt for a session
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.database import get_db
from app.routes.auth import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/prompt-engine", tags=["prompt-engine"])


class PromptGenerateRequest(BaseModel):
    domain: str
    intent: str
    chapter: str | None = None
    grade: int | None = None
    mastery_context: dict[str, str] | None = None
    style: str = "detailed"  # condense | detailed | socratic | gamified


class DSPRequest(BaseModel):
    session_id: str | None = None
    pedagogy_style: str | None = None
    density: str | None = None


@router.post("/generate")
async def generate_prompt(
    req: PromptGenerateRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Generate a context-aware prompt for a given domain and intent.

    Uses the student's full learner state to craft a prompt that will
    produce the most targeted, relevant LLM response.
    """
    from app.services.llm_service import get_llm_service
    from app.services.memory_service import get_memory_service

    # Gather memory context
    mem_svc = get_memory_service()
    memory_ctx = await mem_svc.get_context_string(
        user_id=str(current_user.id),
        query=req.domain,
        max_memories=8,
    )

    # Build prompt engineering context
    context_parts = [
        f"Domain: {req.domain}",
        f"Student Intent: {req.intent}",
    ]
    if req.chapter:
        context_parts.append(f"Chapter: {req.chapter}")
    if req.grade:
        context_parts.append(f"Grade: Class {req.grade} (CBSE)")
    if req.mastery_context:
        mastery_lines = ", ".join(f"{k}: {v}" for k, v in req.mastery_context.items())
        context_parts.append(f"Mastery Levels: {mastery_lines}")
    if memory_ctx:
        context_parts.append(f"Student Memory Context: {memory_ctx[:500]}")

    context_str = "\n".join(context_parts)

    # Generate optimized prompt via LLM
    llm = get_llm_service()
    try:
        response = await llm.complete(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a prompt engineer specialising in educational AI. "
                        "Given a student's context and intent, craft the ideal prompt "
                        "that will produce the best educational response from an AI tutor. "
                        "Your output IS the prompt (not instructions about a prompt)."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Generate an optimised {req.style} educational prompt for:\n"
                        f"{context_str}"
                    ),
                },
            ],
            task_type="reasoning",
            temperature=0.5,
            max_tokens=2048,
        )
        return {
            "generated_prompt": response.content,
            "domain": req.domain,
            "style": req.style,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prompt generation failed: {exc}")


@router.post("/dsp")
async def build_dsp_prompt(
    req: DSPRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Build a Dynamic System Prompt (DSP) for the current session.

    Returns the fully personalised system prompt that would be used
    for the student's next interaction.
    """
    from app.services.dsp_service import build_system_prompt
    from app.services.memory_service import get_memory_service

    prefs = getattr(current_user, "preferences", {}) or {}
    mem_ctx = await get_memory_service().get_context_string(
        user_id=str(current_user.id), max_memories=10
    )

    prompt = build_system_prompt(
        grade=getattr(current_user, "grade", None),
        subject=prefs.get("subject"),
        memory_context=mem_ctx,
        pedagogy_style=req.pedagogy_style or prefs.get("pedagogy_style"),
        density=req.density or prefs.get("density"),
        user_preferences=prefs,
    )

    return {
        "system_prompt": prompt,
        "pedagogy_style": req.pedagogy_style or prefs.get("pedagogy_style", "read_write"),
        "density": req.density or prefs.get("density", "normal"),
    }
