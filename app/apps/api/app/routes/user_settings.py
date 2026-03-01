"""
User API Key Management Route
================================
Allows users to store their own Gemini API key so all LLM calls
are made on their behalf (honoring ALLOW_USER_API_KEYS config).

Routes:
  PUT    /users/me/api-key    — Store/update personal Gemini API key
  DELETE /users/me/api-key    — Remove stored API key
  GET    /users/me/api-key    — Check if key is set (never returns the key)
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.routes.auth import get_current_user

router = APIRouter(prefix="/users/me", tags=["user-settings"])


class ApiKeyRequest(BaseModel):
    gemini_api_key: str = Field(
        ...,
        min_length=10,
        description="Your personal Gemini API key from https://aistudio.google.com/",
    )


@router.put("/api-key")
async def set_user_api_key(
    body: ApiKeyRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Store a user's personal Gemini API key.

    The key is stored in the user's DB record and used for all subsequent
    LLM calls in their sessions, allowing usage beyond the platform's shared quota.
    """
    settings = get_settings()
    if not settings.ALLOW_USER_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User API keys are not enabled on this platform.",
        )

    # Validate key format (basic check)
    key = body.gemini_api_key.strip()
    if not (key.startswith("AI") or len(key) >= 20):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Gemini API key format. Keys should start with 'AI'.",
        )

    # Save to DB
    try:
        from app.models.models import User
        from sqlalchemy import select

        result = await db.execute(select(User).where(User.id == current_user.id))
        user = result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        user.gemini_api_key = key
        await db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save API key: {exc}")

    return {
        "status": "success",
        "message": "Your Gemini API key has been stored. It will be used for all your sessions.",
    }


@router.delete("/api-key")
async def remove_user_api_key(
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Remove the user's stored Gemini API key."""
    from app.models.models import User
    from sqlalchemy import select

    result = await db.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one_or_none()
    if user:
        user.gemini_api_key = None
        await db.commit()

    return {"status": "success", "message": "API key removed. Platform shared key will be used."}


@router.get("/api-key")
async def get_api_key_status(
    current_user: Any = Depends(get_current_user),
) -> dict[str, Any]:
    """Check if the user has a personal API key stored (does NOT return the key itself)."""
    return {
        "has_custom_key": bool(getattr(current_user, "gemini_api_key", None)),
        "key_preview": (
            f"{current_user.gemini_api_key[:8]}..."
            if getattr(current_user, "gemini_api_key", None)
            else None
        ),
        "allow_user_keys_platform": get_settings().ALLOW_USER_API_KEYS,
    }


@router.put("/preferences")
async def update_preferences(
    body: dict[str, Any],
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Update user learning preferences (pedagogy style, content density, etc.).

    Accepted keys:
    - pedagogy_style: visual | auditory | read_write | kinesthetic | socratic | gamified
    - density: condense | normal | expand
    - grade: int (1-12)
    - subject: str
    - theme: str  (light/dark/system)
    """
    allowed_keys = {"pedagogy_style", "density", "grade", "subject", "theme", "notifications"}
    filtered = {k: v for k, v in body.items() if k in allowed_keys}

    if not filtered:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No valid preference keys. Allowed: {allowed_keys}",
        )

    from app.models.models import User
    from sqlalchemy import select

    result = await db.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    existing = user.preferences or {}
    existing.update(filtered)
    user.preferences = existing

    # Also update direct fields if present
    if "grade" in filtered:
        user.grade = int(filtered["grade"])
    if "pedagogy_style" in filtered:
        user.learning_style = filtered["pedagogy_style"]

    await db.commit()
    return {"status": "success", "updated": list(filtered.keys())}
