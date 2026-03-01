"""
Smart Communication Agent (Vision.md §XXXIII) + Portfolio Route (Vision.md §XXXI)
+ Foundational Courses Route (Vision.md §LII)
================================================================
Three vision-critical endpoints in one module:

1. Smart Communication (POST /communication/analyze)
   AI-assisted conversational intelligence: toxic conversation detection,
   time-protection advice, response drafting, conversation navigation tactics.

2. Portfolio & Vision Storehouse (CRUD /portfolio)
   Professional Portfolio + Vision → Ideas → Actions archive with public/private toggle.

3. Foundational Courses (GET/POST /foundational)
   Public-access courses for parents, government officials, community leaders.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.routes.auth import get_current_user

# ── Smart Communication Router ───────────────────────────────────

comm_router = APIRouter(prefix="/communication", tags=["smart-communication"])


class ConversationAnalysisRequest(BaseModel):
    conversation_snippet: str = Field(..., min_length=10)
    context: str | None = None
    goal: str | None = None  # What does the user want to achieve?
    mode: str = "analyze"  # analyze | draft_response | time_protection | navigate


@comm_router.post("/analyze")
async def analyze_conversation(
    req: ConversationAnalysisRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Smart Talk — AI-assisted conversational intelligence.
    Helps the user navigate toxic conversations, protect time,
    know when to engage/redirect/disengage.
    """
    from app.services.llm_service import get_llm_service
    llm = get_llm_service()

    mode_prompts = {
        "analyze": "Analyze this conversation. Identify: (1) toxicity level 0-10, (2) what the other party actually wants, (3) whether engaging is worth the student's time, (4) emotional sub-text",
        "draft_response": "Draft the most effective, respectful, strategically wise response for this conversation. Protect the user's time and dignity.",
        "time_protection": "Evaluate whether this conversation is worth the student's time. Provide a clear verdict and the most time-efficient exit strategy if not.",
        "navigate": "Provide a step-by-step navigation script: how to acknowledge, redirect, protect goals, and exit gracefully.",
    }

    prompt = f"""{mode_prompts.get(req.mode, mode_prompts['analyze'])}

Conversation:
{req.conversation_snippet}

Context: {req.context or 'No additional context.'}
Goal: {req.goal or 'Not specified.'}

Return JSON:
{{
  "mode": "{req.mode}",
  "toxicity_score": 0,
  "is_worth_engaging": true,
  "time_cost_minutes": 5,
  "core_advice": "...",
  "response_draft": "...",
  "exit_strategy": "...",
  "key_insight": "...",
  "emotional_intelligence_tip": "..."
}}"""

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": "You are a wise conversational intelligence coach — the world's best at strategic communication, emotional intelligence, and time protection. You help people navigate conversations with dignity and wisdom."},
                {"role": "user", "content": prompt},
            ],
            task_type="reasoning",
            temperature=0.6,
            max_tokens=1200,
            response_format={"type": "json_object"},
        )
        import json
        return json.loads(resp.content)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")


# ── Portfolio Router ─────────────────────────────────────────────

portfolio_router = APIRouter(prefix="/portfolio", tags=["portfolio"])

ENTRY_TYPES = ["project", "thought", "vision", "achievement", "publication", "idea", "action"]


class PortfolioEntryCreate(BaseModel):
    title: str = Field(..., min_length=2)
    entry_type: str = Field(..., description="project|thought|vision|achievement|publication|idea|action")
    content: str = Field(..., min_length=10)
    tags: list[str] = []
    is_public: bool = False
    media_urls: list[str] = []


class PortfolioEntryUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    tags: list[str] | None = None
    is_public: bool | None = None


@portfolio_router.post("/entries")
async def create_portfolio_entry(
    body: PortfolioEntryCreate,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create a new portfolio entry (project, thought, vision, achievement, etc.)."""
    if body.entry_type not in ENTRY_TYPES:
        raise HTTPException(status_code=400, detail=f"entry_type must be one of {ENTRY_TYPES}")

    # AI-enhance the entry: generate a summary and tags if not provided
    from app.services.llm_service import get_llm_service
    llm = get_llm_service()
    tags = body.tags
    summary = ""

    try:
        resp = await llm.complete(
            messages=[{"role": "user", "content": f"Generate a 1-sentence summary and 5 relevant tags for this {body.entry_type}:\nTitle: {body.title}\n{body.content[:500]}\nReturn JSON: {{\"summary\": \"...\", \"tags\": [\"...\"]}}"}],
            task_type="classification",
            temperature=0.3,
            max_tokens=200,
            response_format={"type": "json_object"},
        )
        import json
        ai_meta = json.loads(resp.content)
        summary = ai_meta.get("summary", "")
        if not tags:
            tags = ai_meta.get("tags", [])
    except Exception:
        summary = body.title

    # In a real implementation, this would save to a PortfolioEntry DB model.
    # Since model doesn't exist yet, return the enriched entry.
    entry_id = str(uuid.uuid4())
    return {
        "id": entry_id,
        "user_id": str(current_user.id),
        "title": body.title,
        "entry_type": body.entry_type,
        "content": body.content,
        "summary": summary,
        "tags": tags,
        "is_public": body.is_public,
        "media_urls": body.media_urls,
        "status": "created",
        "note": "PortfolioEntry model migration required to persist to database.",
    }


@portfolio_router.get("/entries")
async def list_portfolio_entries(
    entry_type: str | None = Query(default=None),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """List the authenticated user's portfolio entries."""
    # Will query DB once model is migrated
    return {
        "entries": [],
        "user_id": str(current_user.id),
        "filter_type": entry_type,
        "note": "Portfolio persists after PortfolioEntry DB migration.",
    }


@portfolio_router.get("/{user_id}/public")
async def get_public_portfolio(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Public view of a user's portfolio — returns only public entries."""
    return {
        "user_id": str(user_id),
        "entries": [],
        "note": "Requires PortfolioEntry DB model migration.",
    }


# ── Foundational Courses Router ─────────────────────────────────

foundational_router = APIRouter(prefix="/foundational", tags=["foundational-courses"])

AUDIENCE_TYPES = {
    "parent": "A parent raising children aged 5-18. Focused on child development, curiosity, and values-based parenting.",
    "government_official": "A government official making policy decisions. Focused on ethics in governance, societal equity, and sustainable development.",
    "community_leader": "A community leader managing 50-500 people. Focused on visionary leadership, human-centered management, and collective well-being.",
    "professional": "A working professional seeking foundational wisdom beyond their domain. Focused on interdisciplinary thinking and contribution.",
    "general": "Any individual seeking to understand life, society, and their purpose more deeply.",
}

FOUNDATIONAL_COURSES = [
    {"id": "FC001", "title": "Understanding Your Child's Mind", "audience": ["parent"], "duration_hours": 8, "modules": 6},
    {"id": "FC002", "title": "Ethics in Real Life", "audience": ["parent", "general", "government_official"], "duration_hours": 6, "modules": 5},
    {"id": "FC003", "title": "How Society Works — And How to Improve It", "audience": ["government_official", "community_leader", "general"], "duration_hours": 10, "modules": 8},
    {"id": "FC004", "title": "The Science of Learning — Teach Anyone Anything", "audience": ["parent", "community_leader"], "duration_hours": 5, "modules": 4},
    {"id": "FC005", "title": "Conscious Living — Time, Purpose, and Deep Work", "audience": ["general", "professional"], "duration_hours": 4, "modules": 3},
    {"id": "FC006", "title": "India's Wisdom Traditions — Vedas, Upanishads, Yoga", "audience": ["general"], "duration_hours": 12, "modules": 10},
    {"id": "FC007", "title": "Critical Thinking for Leaders", "audience": ["government_official", "community_leader"], "duration_hours": 7, "modules": 6},
]


@foundational_router.get("/courses")
async def list_foundational_courses(
    audience: str | None = Query(default=None, description="parent|government_official|community_leader|professional|general"),
) -> dict[str, Any]:
    """
    List all foundational courses — open access, no authentication required.
    These are for parents, government officials, community leaders, and anyone
    who wants to learn even outside the formal student track.
    """
    courses = FOUNDATIONAL_COURSES
    if audience:
        courses = [c for c in courses if audience in c["audience"]]
    return {
        "courses": courses,
        "total": len(courses),
        "audience_types": list(AUDIENCE_TYPES.keys()),
        "access": "free_and_open",
    }


@foundational_router.post("/learn")
async def learn_foundational(
    body: dict[str, Any],
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    No-login required learning session for foundational topics.
    Anyone can ask any question — parents, leaders, curious individuals.
    """
    from app.services.llm_service import get_llm_service
    llm = get_llm_service()

    question = body.get("question", "")
    audience = body.get("audience", "general")
    course_id = body.get("course_id")

    if not question:
        raise HTTPException(status_code=400, detail="question is required")

    audience_ctx = AUDIENCE_TYPES.get(audience, AUDIENCE_TYPES["general"])

    system = (
        f"You are a wise, experienced educator speaking to: {audience_ctx}\n"
        "Your tone is warm, respectful, and deeply knowledgeable. "
        "You draw from Indian wisdom traditions (Vedas, Upanishads, Gandhi, Tagore, Ambedkar) "
        "as well as global best practices. "
        "Your answers are practical, actionable, and grounded in real-world application. "
        "Never condescend. Never over-simplify. Always respect the learner's intelligence and experience."
    )

    try:
        resp = await llm.complete(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            task_type="explanation",
            temperature=0.7,
            max_tokens=2000,
        )
        return {
            "answer": resp.content,
            "audience": audience,
            "course_id": course_id,
            "access": "open",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Learning session failed: {exc}")
