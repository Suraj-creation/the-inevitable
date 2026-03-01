"""
The Inevitable — Database Models
=================================

SQLAlchemy models with pgvector support for the entire platform.
Every model is agent-accessible through the Data Access Layer.

Architecture Law #2: Everything Is Addressable — every row, every
table, every relationship has a programmatic interface.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import Enum as PyEnum
from typing import Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ═══════════════════════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════════════════════


class UserRole(str, PyEnum):
    STUDENT = "student"
    EDUCATOR = "educator"
    ADMIN = "admin"


class LearningMode(str, PyEnum):
    CHAPTER = "chapter"
    LEARN = "learn"


class SessionStatus(str, PyEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ContentType(str, PyEnum):
    PDF = "pdf"
    DOCUMENT = "document"
    TEXT = "text"
    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    URL = "url"


class MasteryLevel(str, PyEnum):
    NOT_STARTED = "not_started"
    BEGINNER = "beginner"
    DEVELOPING = "developing"
    PROFICIENT = "proficient"
    MASTERED = "mastered"


class AgentType(str, PyEnum):
    SUPERVISOR = "supervisor"
    TODO_LIST = "todo_list"
    AUTO_NOTE = "auto_note"
    PRACTICE = "practice"
    REVISION = "revision"
    WORLD_TODAY = "world_today"
    SOCIO_ETHICAL = "socio_ethical"
    MICRO_RESEARCH = "micro_research"
    INTERDISCIPLINARY = "interdisciplinary"
    CONCEPT_MASTERY = "concept_mastery"
    CONTENT_CURATION = "content_curation"
    RESEARCH_ASSISTANT = "research_assistant"
    LESSON_PLANNING = "lesson_planning"
    ASSESSMENT = "assessment"
    PROGRESS_TRACKING = "progress_tracking"
    GRADING = "grading"
    PROFESSIONAL_DEV = "professional_dev"
    TRANSCRIPTION = "transcription"
    CUSTOM = "custom"


class NoteType(str, PyEnum):
    SHORT = "short"
    DETAILED = "detailed"


# ═══════════════════════════════════════════════════════════════
# MIXINS
# ═══════════════════════════════════════════════════════════════


class TimestampMixin:
    """Adds created_at and updated_at columns to any model."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default_factory=lambda: datetime.now(UTC),
        init=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default_factory=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        init=False,
    )


# ═══════════════════════════════════════════════════════════════
# USER & AUTH MODELS
# ═══════════════════════════════════════════════════════════════


class User(Base, TimestampMixin):
    """
    Core user model. Every learner and educator has a user record.
    Agents access user data through the User Management API.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.STUDENT)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Profile
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    bio: Mapped[Optional[str]] = mapped_column(Text, default=None)
    grade: Mapped[Optional[int]] = mapped_column(Integer, default=None)  # Class 1-12

    # Preferences (agent-modifiable)
    preferences: Mapped[dict] = mapped_column(JSONB, default_factory=dict, init=False)
    learning_style: Mapped[Optional[str]] = mapped_column(String(50), default=None)

    # User-provided API keys
    gemini_api_key: Mapped[Optional[str]] = mapped_column(String(255), default=None)

    # Relationships
    sessions: Mapped[list["LearningSession"]] = relationship(
        back_populates="user", init=False, default_factory=list
    )
    notes: Mapped[list["Note"]] = relationship(
        back_populates="user", init=False, default_factory=list
    )
    documents: Mapped[list["Document"]] = relationship(
        back_populates="user", init=False, default_factory=list
    )
    progress_records: Mapped[list["ProgressRecord"]] = relationship(
        back_populates="user", init=False, default_factory=list
    )


# ═══════════════════════════════════════════════════════════════
# SUBJECT & CURRICULUM MODELS
# ═══════════════════════════════════════════════════════════════


class Subject(Base, TimestampMixin):
    """
    Academic subject (e.g., Physics, Chemistry, Mathematics).
    Supports CBSE Class 1-12 and flexible custom subjects.
    """

    __tablename__ = "subjects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    name: Mapped[str] = mapped_column(String(100), index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    grade_level: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    icon: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    is_cbse: Mapped[bool] = mapped_column(Boolean, default=False)
    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )

    # Relationships
    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="subject", init=False, default_factory=list
    )


class Chapter(Base, TimestampMixin):
    """
    A chapter within a subject. Created by users (student mode)
    or educators (educator mode). Each chapter maintains persistent
    context and learning progress.
    """

    __tablename__ = "chapters"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    title: Mapped[str] = mapped_column(String(255))
    subject_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("subjects.id"), index=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    # The abstract overview generated by the To-Do List Agent
    abstract_overview: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Agent-generated metadata
    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )

    # Relationships
    subject: Mapped["Subject"] = relationship(back_populates="chapters", init=False)
    todo_items: Mapped[list["TodoItem"]] = relationship(
        back_populates="chapter", init=False, default_factory=list
    )
    sessions: Mapped[list["LearningSession"]] = relationship(
        back_populates="chapter", init=False, default_factory=list
    )


# ═══════════════════════════════════════════════════════════════
# LEARNING SESSION & TODO MODELS
# ═══════════════════════════════════════════════════════════════


class LearningSession(Base, TimestampMixin):
    """
    A learning session — either a persistent Chapter session or
    a flexible Learn-mode session. The Supervisor Agent manages
    session state, delegates to sub-agents, and preserves context.
    """

    __tablename__ = "learning_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    mode: Mapped[LearningMode] = mapped_column(Enum(LearningMode))
    chapter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("chapters.id"), default=None, index=True
    )
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus), default=SessionStatus.ACTIVE
    )
    title: Mapped[Optional[str]] = mapped_column(String(255), default=None)

    # Current position in the learning sequence
    current_todo_index: Mapped[int] = mapped_column(Integer, default=0)

    # Agent state — serialized conversation history and context
    agent_state: Mapped[dict] = mapped_column(JSONB, default_factory=dict, init=False)

    # Dynamic System Prompt — evolves with learner context
    system_prompt: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Session analytics
    total_time_seconds: Mapped[int] = mapped_column(Integer, default=0, init=False)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="sessions", init=False)
    chapter: Mapped[Optional["Chapter"]] = relationship(
        back_populates="sessions", init=False, default=None
    )
    messages: Mapped[list["Message"]] = relationship(
        back_populates="session", init=False, default_factory=list
    )

    __table_args__ = (
        Index("ix_session_user_status", "user_id", "status"),
    )


class TodoItem(Base, TimestampMixin):
    """
    A single item in the hierarchical To-Do List generated by the
    To-Do List Agent. Represents one concept or learning step.
    """

    __tablename__ = "todo_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chapters.id"), index=True
    )
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("todo_items.id"), default=None
    )
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    mastery_level: Mapped[MasteryLevel] = mapped_column(
        Enum(MasteryLevel), default=MasteryLevel.NOT_STARTED
    )

    # The LLM-generated content for this todo item
    content: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Relationships
    chapter: Mapped["Chapter"] = relationship(back_populates="todo_items", init=False)
    children: Mapped[list["TodoItem"]] = relationship(init=False, default_factory=list)


# ═══════════════════════════════════════════════════════════════
# CONVERSATION & MESSAGE MODELS
# ═══════════════════════════════════════════════════════════════


class Message(Base, TimestampMixin):
    """
    A single message in a learning session conversation.
    Stores both user messages and agent responses with full metadata.
    """

    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("learning_sessions.id"), index=True
    )
    role: Mapped[str] = mapped_column(String(20))  # "user", "assistant", "system"
    content: Mapped[str] = mapped_column(Text)
    agent_type: Mapped[Optional[str]] = mapped_column(String(50), default=None)

    # Token usage tracking
    prompt_tokens: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    completion_tokens: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    model_used: Mapped[Optional[str]] = mapped_column(String(100), default=None)

    # Source citations from RAG
    citations: Mapped[Optional[dict]] = mapped_column(JSONB, default=None)

    # Metadata (agent decisions, tool calls, etc.)
    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )

    # Relationships
    session: Mapped["LearningSession"] = relationship(
        back_populates="messages", init=False
    )

    __table_args__ = (
        Index("ix_message_session_created", "session_id", "created_at"),
    )


# ═══════════════════════════════════════════════════════════════
# DOCUMENT & CONTENT MODELS (RAG Pipeline Input)
# ═══════════════════════════════════════════════════════════════


class Document(Base, TimestampMixin):
    """
    An uploaded document (PDF, DOCX, etc.) that enters the Agentic
    RAG Pipeline. PageIndex builds tree indexes for long documents;
    vector embeddings are created for cross-document search.
    """

    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    content_type: Mapped[ContentType] = mapped_column(Enum(ContentType))
    file_path: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(Integer, default=None)

    # Processing status
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    processing_error: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # PageIndex tree structure (for reasoning-based retrieval)
    tree_index: Mapped[Optional[dict]] = mapped_column(JSONB, default=None, init=False)
    has_tree_index: Mapped[bool] = mapped_column(Boolean, default=False, init=False)

    # Vector embedding status
    is_vectorized: Mapped[bool] = mapped_column(Boolean, default=False, init=False)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, init=False)

    # Content metadata
    page_count: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, default=None)
    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="documents", init=False)


# ═══════════════════════════════════════════════════════════════
# NOTE MODELS (Auto Note Builder output)
# ═══════════════════════════════════════════════════════════════


class Note(Base, TimestampMixin):
    """
    Notes generated by the Auto Note Builder Agent.
    Short notes for quick review, detailed notes for deep study.
    Living documents that evolve with learner progress.
    """

    __tablename__ = "notes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    content: Mapped[str] = mapped_column(Text)
    note_type: Mapped[NoteType] = mapped_column(Enum(NoteType))
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("learning_sessions.id"), default=None
    )
    subject: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), default_factory=list, init=False
    )

    # Version tracking — notes evolve over time
    version: Mapped[int] = mapped_column(Integer, default=1, init=False)
    is_latest: Mapped[bool] = mapped_column(Boolean, default=True, init=False)

    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="notes", init=False)


# ═══════════════════════════════════════════════════════════════
# PRACTICE & ASSESSMENT MODELS
# ═══════════════════════════════════════════════════════════════


class PracticeSet(Base, TimestampMixin):
    """
    A set of practice problems generated by the Practice Mode Agent.
    Supports all permutations: concept-specific, cross-concept,
    interdisciplinary, and adaptive difficulty.
    """

    __tablename__ = "practice_sets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("learning_sessions.id"), default=None
    )
    subject: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    difficulty_level: Mapped[int] = mapped_column(Integer, default=1)  # 1-5
    total_problems: Mapped[int] = mapped_column(Integer, default=0)
    completed_problems: Mapped[int] = mapped_column(Integer, default=0, init=False)
    score: Mapped[Optional[float]] = mapped_column(Float, default=None)

    # Problems stored as JSONB array
    problems: Mapped[list[dict]] = mapped_column(
        JSONB, default_factory=list, init=False
    )

    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )


# ═══════════════════════════════════════════════════════════════
# PROGRESS & ANALYTICS MODELS
# ═══════════════════════════════════════════════════════════════


class ProgressRecord(Base, TimestampMixin):
    """
    Tracks learner progress across subjects, concepts, and skills.
    The Analytics Engine and Revision Agent read this data to
    personalize the learning experience.
    """

    __tablename__ = "progress_records"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    subject: Mapped[str] = mapped_column(String(100), index=True)
    concept: Mapped[str] = mapped_column(String(255))
    mastery_level: Mapped[MasteryLevel] = mapped_column(
        Enum(MasteryLevel), default=MasteryLevel.NOT_STARTED
    )
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    practice_count: Mapped[int] = mapped_column(Integer, default=0, init=False)
    error_count: Mapped[int] = mapped_column(Integer, default=0, init=False)

    # Spaced repetition data
    next_review_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None
    )
    review_interval_days: Mapped[int] = mapped_column(Integer, default=1, init=False)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5, init=False)

    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )

    # Relationships
    user: Mapped["User"] = relationship(
        back_populates="progress_records", init=False
    )

    __table_args__ = (
        Index("ix_progress_user_subject", "user_id", "subject"),
        UniqueConstraint("user_id", "subject", "concept", name="uq_progress_user_concept"),
    )


# ═══════════════════════════════════════════════════════════════
# AGENT CONFIGURATION MODELS
# ═══════════════════════════════════════════════════════════════


class AgentConfig(Base, TimestampMixin):
    """
    Stored agent configurations — the YAML blueprints materialized
    in the database. The Agent Factory reads these to spawn agents.
    """

    __tablename__ = "agent_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default_factory=uuid.uuid4, init=False
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    agent_type: Mapped[AgentType] = mapped_column(Enum(AgentType))
    version: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Full agent configuration (model, tools, guardrails, etc.)
    config: Mapped[dict] = mapped_column(JSONB, default_factory=dict)

    # System prompt template
    system_prompt_template: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Tool permissions
    allowed_tools: Mapped[list[str]] = mapped_column(
        ARRAY(String), default_factory=list, init=False
    )

    metadata_: Mapped[dict] = mapped_column(
        "metadata", JSONB, default_factory=dict, init=False
    )
