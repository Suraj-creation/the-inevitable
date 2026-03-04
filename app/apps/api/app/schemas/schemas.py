"""
The Inevitable — API Schemas (Pydantic Models)
===============================================

Request/response schemas for every API endpoint. Agents interact
with these schemas to compose requests and validate responses.
Every field is typed, documented, and agent-discoverable via OpenAPI.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ═══════════════════════════════════════════════════════════════
# BASE SCHEMAS
# ═══════════════════════════════════════════════════════════════


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseSchema):
    """Standard paginated response wrapper."""

    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class HealthResponse(BaseSchema):
    """Health check response."""

    status: str = "healthy"
    version: str
    environment: str


# ═══════════════════════════════════════════════════════════════
# AUTH SCHEMAS
# ═══════════════════════════════════════════════════════════════


class UserRegister(BaseSchema):
    """Registration request schema."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    role: str = Field(default="student", pattern="^(student|educator)$")
    grade: Optional[int] = Field(default=None, ge=1, le=12)


class UserLogin(BaseSchema):
    """Login request schema."""

    email: EmailStr
    password: str


class TokenResponse(BaseSchema):
    """JWT token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenRefresh(BaseSchema):
    """Token refresh request."""

    refresh_token: str


class UserResponse(BaseSchema):
    """Public user profile response."""

    id: uuid.UUID
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    grade: Optional[int] = None
    learning_style: Optional[str] = None
    created_at: datetime


class UserUpdate(BaseSchema):
    """Profile update request."""

    full_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    grade: Optional[int] = Field(default=None, ge=1, le=12)
    learning_style: Optional[str] = None
    preferences: Optional[dict] = None
    gemini_api_key: Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# SUBJECT & CHAPTER SCHEMAS
# ═══════════════════════════════════════════════════════════════


class SubjectResponse(BaseSchema):
    """Subject response schema."""

    id: uuid.UUID
    name: str
    slug: str
    description: Optional[str] = None
    grade_level: Optional[int] = None
    icon: Optional[str] = None
    is_cbse: bool


class ChapterCreate(BaseSchema):
    """Create a new chapter."""

    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    subject_id: uuid.UUID


class ChapterResponse(BaseSchema):
    """Chapter response schema."""

    id: uuid.UUID
    title: str
    description: Optional[str] = None
    subject_id: uuid.UUID
    abstract_overview: Optional[str] = None
    created_at: datetime


class ChapterDetail(ChapterResponse):
    """Detailed chapter response with todo items."""

    todo_items: list["TodoItemResponse"] = []


# ═══════════════════════════════════════════════════════════════
# LEARNING SESSION SCHEMAS
# ═══════════════════════════════════════════════════════════════


class SessionCreate(BaseSchema):
    """Create a new learning session."""

    mode: str = Field(pattern="^(chapter|learn)$")
    chapter_id: Optional[uuid.UUID] = None
    title: Optional[str] = None
    subject_id: Optional[uuid.UUID] = None  # For learn mode


class SessionResponse(BaseSchema):
    """Learning session response."""

    id: uuid.UUID
    user_id: uuid.UUID
    chapter_id: Optional[uuid.UUID] = None
    mode: str
    status: str
    title: Optional[str] = None
    current_todo_index: int
    total_time_seconds: int
    created_at: datetime
    updated_at: datetime


class SessionDetail(SessionResponse):
    """Detailed session with messages and context."""

    messages: list["MessageResponse"] = []
    system_prompt: Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# MESSAGE & CHAT SCHEMAS
# ═══════════════════════════════════════════════════════════════


class MessageCreate(BaseSchema):
    """Send a message in a learning session."""

    content: str = Field(min_length=1, max_length=50000)


class MessageResponse(BaseSchema):
    """Message response with agent metadata."""

    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    content: str
    agent_type: Optional[str] = None
    model_used: Optional[str] = None
    citations: Optional[dict] = None
    created_at: datetime


class StreamChunk(BaseSchema):
    """SSE streaming chunk for real-time agent responses."""

    type: str  # "token", "citation", "agent_switch", "complete", "error"
    content: str = ""
    agent_type: Optional[str] = None
    metadata: Optional[dict] = None


# ═══════════════════════════════════════════════════════════════
# TODO ITEM SCHEMAS
# ═══════════════════════════════════════════════════════════════


class TodoItemResponse(BaseSchema):
    """Todo item response."""

    id: uuid.UUID
    title: str
    description: Optional[str] = None
    order_index: int
    is_completed: bool
    mastery_level: str
    content: Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# DOCUMENT & RAG SCHEMAS
# ═══════════════════════════════════════════════════════════════


class DocumentUpload(BaseSchema):
    """Document upload metadata (file sent as multipart)."""

    title: str = Field(min_length=1, max_length=500)
    content_type: str = Field(pattern="^(pdf|document|text|video|audio|image|url)$")


class DocumentResponse(BaseSchema):
    """Document response."""

    id: uuid.UUID
    title: str
    content_type: str
    file_size_bytes: Optional[int] = None
    is_processed: bool
    has_tree_index: bool
    is_vectorized: bool
    chunk_count: int
    page_count: Optional[int] = None
    created_at: datetime


class RAGQueryRequest(BaseSchema):
    """Agentic RAG query request."""

    query: str = Field(min_length=1, max_length=5000)
    document_ids: Optional[list[uuid.UUID]] = None
    max_results: int = Field(default=10, ge=1, le=50)
    retrieval_strategy: Optional[str] = Field(
        default=None,
        description="Force a specific strategy: 'reasoning', 'vector', 'hybrid', or None for agent-decided",
    )


class RAGResult(BaseSchema):
    """A single RAG retrieval result."""

    content: str
    source: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    confidence: float
    retrieval_method: str  # "pageindex", "vector", "keyword", "web"


class RAGResponse(BaseSchema):
    """Agentic RAG query response."""

    results: list[RAGResult]
    strategy_used: str
    total_results: int
    query_plan: Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# NOTE SCHEMAS
# ═══════════════════════════════════════════════════════════════


class NoteCreate(BaseSchema):
    """Create a note (or request auto-generation)."""

    title: str = Field(min_length=1, max_length=500)
    content: Optional[str] = None  # If None, auto-generated by Note Agent
    note_type: str = Field(pattern="^(short|detailed)$")
    session_id: Optional[uuid.UUID] = None
    subject: Optional[str] = None
    tags: Optional[list[str]] = None
    auto_generate: bool = False


class NoteResponse(BaseSchema):
    """Note response."""

    id: uuid.UUID
    title: str
    content: str
    note_type: str
    subject: Optional[str] = None
    tags: list[str] = []
    version: int
    created_at: datetime
    updated_at: datetime


# ═══════════════════════════════════════════════════════════════
# PRACTICE SCHEMAS
# ═══════════════════════════════════════════════════════════════


class PracticeCreate(BaseSchema):
    """Request practice problem generation."""

    scope: str = Field(
        pattern="^(current_concept|all_concepts|custom)$",
        description="'current_concept' or 'all_concepts' or 'custom'",
    )
    session_id: Optional[uuid.UUID] = None
    subject: Optional[str] = None
    difficulty: int = Field(default=1, ge=1, le=5)
    count: int = Field(default=10, ge=1, le=50)
    custom_topics: Optional[list[str]] = None


class ProblemResponse(BaseSchema):
    """A single practice problem."""

    id: str
    question: str
    options: Optional[list[str]] = None  # For MCQ
    difficulty: int
    topic: str
    solution: Optional[str] = None  # Hidden until revealed
    hints: list[str] = []


class PracticeSetResponse(BaseSchema):
    """Practice set response."""

    id: uuid.UUID
    title: str
    subject: Optional[str] = None
    difficulty_level: int
    total_problems: int
    completed_problems: int
    score: Optional[float] = None
    problems: list[ProblemResponse] = []
    created_at: datetime


# ═══════════════════════════════════════════════════════════════
# PROGRESS SCHEMAS
# ═══════════════════════════════════════════════════════════════


class ReviewSubmission(BaseSchema):
    """Request body for submitting a spaced-repetition review rating."""

    record_id: uuid.UUID
    quality: int  # SM-2 quality: 0-5 (1=Again, 3=Hard, 4=Good, 5=Easy)


class ProgressResponse(BaseSchema):
    """Progress record response."""

    id: uuid.UUID
    subject: str
    concept: str
    mastery_level: str
    confidence_score: float
    practice_count: int
    error_count: int
    ease_factor: float = 2.5
    review_interval_days: int = 1
    next_review_at: Optional[datetime] = None
    total_attempts: int = 0  # alias for practice_count
    correct_attempts: int = 0  # practice_count - error_count
    updated_at: Optional[datetime] = None


class ProgressSummary(BaseSchema):
    """Aggregated progress summary for a user."""

    total_subjects: int
    total_concepts: int
    mastery_distribution: dict[str, int]
    overall_mastery_percentage: float
    concepts_due_for_review: int
    average_confidence: float
    total_study_time_seconds: int
    subject_breakdown: dict[str, dict[str, Any]]
