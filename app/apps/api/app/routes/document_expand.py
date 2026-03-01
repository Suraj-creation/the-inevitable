"""
PDF Select-to-Expand Endpoint
==============================
Implements Vision.md §XIX + Comprehensive.md §IV:
"When the user selects any term, keyword, paragraph, line or phrase within
the PDF preview — the layout splits and the other half becomes the
Expansion Pane — a deep, contextual, comprehensive explanation."

Routes:
  POST /documents/{doc_id}/expand       — Expand selected text from PDF
  POST /documents/{doc_id}/chat         — Contextual chat anchored to a selection
  GET  /documents/{doc_id}/outline      — AI-generated chapter outline of the PDF
  POST /documents/reflect               — Generate RRR reflection questions for selection
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.routes.auth import get_current_user

router = APIRouter(prefix="/documents", tags=["documents"])


# ── Request / Response Models ──────────────────────────────────────


class ExpandRequest(BaseModel):
    selected_text: str = Field(..., min_length=3, description="Text selected by user in the PDF")
    page: int = Field(default=1, ge=1)
    context_above: str = Field(default="", description="~200 chars above the selection")
    context_below: str = Field(default="", description="~200 chars below the selection")
    expand_mode: str = Field(default="deep", description="deep | quick | socratic | analogy")


class ContinuationRequest(BaseModel):
    selected_text: str
    conversation_history: list[dict[str, str]] = []
    follow_up_question: str


class ReflectRequest(BaseModel):
    selected_text: str
    subject: str | None = None


# ── Helpers ────────────────────────────────────────────────────────


async def _get_document_or_404(doc_id: uuid.UUID, user_id, db: AsyncSession):
    """Retrieve document and verify ownership."""
    from app.models.models import Document
    from sqlalchemy import select

    result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.user_id == user_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return doc


# ── Route Handlers ─────────────────────────────────────────────────


@router.post("/{doc_id}/expand")
async def expand_selection(
    doc_id: uuid.UUID,
    req: ExpandRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Core innovation from the Vision: PDF select-to-expand.

    Takes selected text + surrounding context and returns:
    - A deep, multi-layered expansion (definitions, principles, analogies,
      real-world applications, historical context, cross-concept connections)
    - Suggested follow-up questions to keep the student curious
    - Related concepts to explore next
    """
    doc = await _get_document_or_404(doc_id, current_user.id, db)

    from app.services.llm_service import get_llm_service
    from app.services.memory_service import get_memory_service
    from app.services.dsp_service import build_system_prompt

    # Get student context for personalised expansion
    mem_svc = get_memory_service()
    memory_ctx = await mem_svc.get_context_string(
        user_id=str(current_user.id), query=req.selected_text, max_memories=5
    )

    prefs = getattr(current_user, "preferences", {}) or {}
    system_prompt = build_system_prompt(
        grade=getattr(current_user, "grade", None),
        memory_context=memory_ctx,
        pedagogy_style=prefs.get("pedagogy_style"),
        density="expand",  # Always expand in select-to-expand mode
    )

    mode_instructions = {
        "deep": "Provide a comprehensive, layered explanation. Cover: definition, underlying principles, real-world applications, historical context, Indian examples, connections to other concepts, and one surprising/counterintuitive insight.",
        "quick": "Provide a crisp, clear explanation in 3-4 sentences. Then ask one thought-provoking question.",
        "socratic": "Do NOT explain directly. Instead, ask 3 guiding questions that lead the student to discover the meaning themselves.",
        "analogy": "Explain ONLY through 3 analogies — one everyday, one from nature/sports, one from Indian culture. Then briefly state the core principle.",
    }

    expand_instruction = mode_instructions.get(req.expand_mode, mode_instructions["deep"])

    context_block = ""
    if req.context_above:
        context_block += f"Text before selection:\n{req.context_above}\n\n"
    if req.context_below:
        context_block += f"Text after selection:\n{req.context_below}\n\n"

    user_message = f"""The student selected this text from their textbook ({doc.original_filename}):

"{req.selected_text}" (page {req.page})

{context_block}Instruction: {expand_instruction}

After your expansion, provide:
1. 3 follow-up questions to keep curiosity alive
2. 2-3 related concepts/terms worth exploring next"""

    llm = get_llm_service()
    try:
        response = await llm.complete(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            task_type="explanation",
            temperature=0.6,
            max_tokens=3000,
        )
        return {
            "expansion": response.content,
            "selected_text": req.selected_text,
            "page": req.page,
            "expand_mode": req.expand_mode,
            "document_name": doc.original_filename,
            "doc_id": str(doc_id),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Expansion failed: {exc}")


@router.post("/{doc_id}/expand/chat")
async def expand_chat(
    doc_id: uuid.UUID,
    req: ContinuationRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Contextual chat anchored to a PDF selection.
    Full context of the original selection is maintained throughout the conversation.
    """
    doc = await _get_document_or_404(doc_id, current_user.id, db)

    from app.services.llm_service import get_llm_service
    from app.services.dsp_service import build_system_prompt

    prefs = getattr(current_user, "preferences", {}) or {}
    system_prompt = (
        build_system_prompt(
            grade=getattr(current_user, "grade", None),
            pedagogy_style=prefs.get("pedagogy_style"),
        )
        + f"\n\nThe student is exploring this selected passage from their textbook:\n\"{req.selected_text}\"\n"
        "All your responses should remain grounded in this context unless the student explicitly asks to move elsewhere."
    )

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(req.conversation_history[-10:])  # last 10 turns for context
    messages.append({"role": "user", "content": req.follow_up_question})

    llm = get_llm_service()
    try:
        response = await llm.complete(messages=messages, task_type="conversation", temperature=0.7, max_tokens=2000)
        return {"response": response.content, "doc_id": str(doc_id)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}")


@router.get("/{doc_id}/outline")
async def get_document_outline(
    doc_id: uuid.UUID,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Generate an AI-powered outline of the document with key concepts per section.
    Enables students to navigate the document by concept, not just page.
    """
    doc = await _get_document_or_404(doc_id, current_user.id, db)

    from app.services.rag_service import get_rag_service
    from app.services.llm_service import get_llm_service
    rag = get_rag_service()
    llm = get_llm_service()

    # Pull full document content via RAG chunks
    try:
        chunks = await rag.get_document_chunks(str(doc_id), limit=30)
        doc_sample = "\n\n".join(c.get("content", "") for c in chunks[:15])
    except Exception:
        doc_sample = f"[Could not retrieve chunks for {doc.original_filename}]"

    prompt = f"""Analyse this document excerpt from "{doc.original_filename}" and generate a structured outline.

Document sample:
{doc_sample[:3000]}

Return JSON:
{{
  "title": "document title or inferred title",
  "sections": [
    {{
      "heading": "section name",
      "page_start": 1,
      "key_concepts": ["concept1", "concept2"],
      "summary": "1-sentence section summary",
      "bloom_level": "remember|understand|apply|analyse|evaluate|create"
    }}
  ],
  "total_concepts": 15,
  "difficulty_level": "foundation|intermediate|advanced",
  "prerequisites": ["concept users should already know"]
}}"""

    response = await llm.complete(
        messages=[{"role": "user", "content": prompt}],
        task_type="reasoning",
        temperature=0.3,
        max_tokens=2000,
        response_format={"type": "json_object"},
    )
    import json
    try:
        outline = json.loads(response.content)
    except Exception:
        outline = {"title": doc.original_filename, "sections": [], "error": "outline generation failed"}

    return {**outline, "doc_id": str(doc_id), "filename": doc.original_filename}


@router.post("/{doc_id}/reflect")
async def reflect_on_selection(
    doc_id: uuid.UUID,
    req: ReflectRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Generate RRR (Reflection-Relation-Realization) questions for selected text.
    Implements the Vision's 'tests of reflection, not memory' mandate.
    """
    from app.services.rrr_service import generate_rrr_assessment
    doc = await _get_document_or_404(doc_id, current_user.id, db)
    prefs = getattr(current_user, "preferences", {}) or {}

    result = await generate_rrr_assessment(
        concept=req.selected_text[:200],
        subject=req.subject or prefs.get("subject", "General"),
        grade=getattr(current_user, "grade", 10),
    )
    return {**result, "doc_id": str(doc_id)}
