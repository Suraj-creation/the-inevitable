"""
Initial schema — all core tables

Revision ID: 0001
Revises: None
Create Date: 2025-01-01 00:00:00.000000+00:00

Creates the full schema for The Inevitable platform:
  - users, subjects, chapters, todo_items
  - learning_sessions, messages
  - documents, notes
  - practice_sets, progress_records
  - agent_configs
  - pgvector extension
"""

from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# Revision identifiers
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, tuple[str, ...], None] = None
depends_on: Union[str, tuple[str, ...], None] = None


def upgrade() -> None:
    """Create all tables and indexes."""

    # ── Enable pgvector extension ────────────────────────────
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # ── ENUM types ───────────────────────────────────────────
    user_role = postgresql.ENUM("student", "educator", "admin", name="userrole", create_type=True)
    learning_mode = postgresql.ENUM("chapter", "learn", name="learningmode", create_type=True)
    session_status = postgresql.ENUM(
        "active", "paused", "completed", "archived", name="sessionstatus", create_type=True
    )
    content_type = postgresql.ENUM(
        "pdf", "document", "text", "video", "audio", "image", "url",
        name="contenttype", create_type=True,
    )
    mastery_level = postgresql.ENUM(
        "not_started", "beginner", "developing", "proficient", "mastered",
        name="masterylevel", create_type=True,
    )
    agent_type = postgresql.ENUM(
        "supervisor", "todo_list", "auto_note", "practice", "revision",
        "world_today", "socio_ethical", "micro_research", "interdisciplinary",
        "concept_mastery", "content_curation", "research_assistant",
        "lesson_planning", "assessment", "progress_tracking", "grading",
        "professional_dev", "transcription", "custom",
        name="agenttype", create_type=True,
    )
    note_type = postgresql.ENUM("short", "detailed", name="notetype", create_type=True)

    user_role.create(op.get_bind(), checkfirst=True)
    learning_mode.create(op.get_bind(), checkfirst=True)
    session_status.create(op.get_bind(), checkfirst=True)
    content_type.create(op.get_bind(), checkfirst=True)
    mastery_level.create(op.get_bind(), checkfirst=True)
    agent_type.create(op.get_bind(), checkfirst=True)
    note_type.create(op.get_bind(), checkfirst=True)

    # ── users ────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("username", sa.String(100), unique=True, nullable=False, index=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("role", user_role, nullable=False, server_default="student"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("is_verified", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("bio", sa.Text, nullable=True),
        sa.Column("grade", sa.Integer, nullable=True),
        sa.Column("preferences", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("learning_style", sa.String(50), nullable=True),
        sa.Column("gemini_api_key", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── subjects ─────────────────────────────────────────────
    op.create_table(
        "subjects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("name", sa.String(100), nullable=False, index=True),
        sa.Column("slug", sa.String(100), unique=True, nullable=False, index=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("grade_level", sa.Integer, nullable=True),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("is_cbse", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── chapters ─────────────────────────────────────────────
    op.create_table(
        "chapters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("subject_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("subjects.id"), nullable=False, index=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("order_index", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("abstract_overview", sa.Text, nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── todo_items ───────────────────────────────────────────
    op.create_table(
        "todo_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("chapter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chapters.id"), nullable=False, index=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("order_index", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("todo_items.id"), nullable=True),
        sa.Column("is_completed", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("mastery_level", mastery_level, nullable=False, server_default="not_started"),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── learning_sessions ────────────────────────────────────
    op.create_table(
        "learning_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("chapter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chapters.id"), nullable=True, index=True),
        sa.Column("mode", learning_mode, nullable=False),
        sa.Column("status", session_status, nullable=False, server_default="active"),
        sa.Column("title", sa.String(255), nullable=True),
        sa.Column("current_todo_index", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("agent_state", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("system_prompt", sa.Text, nullable=True),
        sa.Column("total_time_seconds", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_session_user_status", "learning_sessions", ["user_id", "status"])

    # ── messages ─────────────────────────────────────────────
    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("learning_sessions.id"), nullable=False, index=True),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("agent_type", sa.String(50), nullable=True),
        sa.Column("prompt_tokens", sa.Integer, nullable=True),
        sa.Column("completion_tokens", sa.Integer, nullable=True),
        sa.Column("model_used", sa.String(100), nullable=True),
        sa.Column("citations", postgresql.JSONB, nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_message_session_created", "messages", ["session_id", "created_at"])

    # ── documents ────────────────────────────────────────────
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("content_type", content_type, nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=True),
        sa.Column("file_size_bytes", sa.Integer, nullable=True),
        sa.Column("is_processed", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("processing_error", sa.Text, nullable=True),
        sa.Column("tree_index", postgresql.JSONB, nullable=True),
        sa.Column("has_tree_index", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("is_vectorized", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("chunk_count", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("extracted_text", sa.Text, nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── notes ────────────────────────────────────────────────
    op.create_table(
        "notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("learning_sessions.id"), nullable=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("note_type", note_type, nullable=False),
        sa.Column("subject", sa.String(100), nullable=True),
        sa.Column("tags", postgresql.ARRAY(sa.String), nullable=False, server_default=sa.text("ARRAY[]::varchar[]")),
        sa.Column("version", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column("is_latest", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── practice_sets ────────────────────────────────────────
    op.create_table(
        "practice_sets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("learning_sessions.id"), nullable=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("subject", sa.String(100), nullable=True),
        sa.Column("difficulty_level", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column("total_problems", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("completed_problems", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("score", sa.Float, nullable=True),
        sa.Column("problems", postgresql.JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── progress_records ─────────────────────────────────────
    op.create_table(
        "progress_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("subject", sa.String(100), nullable=False, index=True),
        sa.Column("concept", sa.String(255), nullable=False),
        sa.Column("mastery_level", mastery_level, nullable=False, server_default="not_started"),
        sa.Column("confidence_score", sa.Float, nullable=False, server_default=sa.text("0.0")),
        sa.Column("practice_count", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("error_count", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_interval_days", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column("ease_factor", sa.Float, nullable=False, server_default=sa.text("2.5")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_progress_user_subject", "progress_records", ["user_id", "subject"])
    op.create_unique_constraint("uq_progress_user_concept", "progress_records", ["user_id", "subject", "concept"])

    # ── agent_configs ────────────────────────────────────────
    op.create_table(
        "agent_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("name", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("agent_type", agent_type, nullable=False),
        sa.Column("version", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("config", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("system_prompt_template", sa.Text, nullable=True),
        sa.Column("allowed_tools", postgresql.ARRAY(sa.String), nullable=False, server_default=sa.text("ARRAY[]::varchar[]")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    """Drop all tables and types in reverse order."""
    op.drop_table("agent_configs")
    op.drop_table("progress_records")
    op.drop_table("practice_sets")
    op.drop_table("notes")
    op.drop_table("documents")
    op.drop_table("messages")
    op.drop_table("learning_sessions")
    op.drop_table("todo_items")
    op.drop_table("chapters")
    op.drop_table("subjects")
    op.drop_table("users")

    # Drop enum types
    op.execute("DROP TYPE IF EXISTS notetype")
    op.execute("DROP TYPE IF EXISTS agenttype")
    op.execute("DROP TYPE IF EXISTS masterylevel")
    op.execute("DROP TYPE IF EXISTS contenttype")
    op.execute("DROP TYPE IF EXISTS sessionstatus")
    op.execute("DROP TYPE IF EXISTS learningmode")
    op.execute("DROP TYPE IF EXISTS userrole")
