"""
Additional tables for Phase 2-3 features

Revision ID: 0002
Revises: 0001_initial
Create Date: 2025-01-15 00:00:00.000000+00:00

Adds:
  - portfolio_entries — portfolio tracking for students
  - student_research_projects — micro-research projects
  - deep_work_sessions — focus/deep work tracking
  - user_learning_protocols — personalized learning protocols
  - collective_metrics — aggregate analytics for educators
  - refresh_tokens — token revocation support
"""

from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# Revision identifiers
revision: str = "0002_additional_tables"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, tuple[str, ...], None] = None
depends_on: Union[str, tuple[str, ...], None] = None


def upgrade() -> None:
    """Create additional tables for Phase 2-3 features."""

    # ── portfolio_entries ─────────────────────────────────────
    op.create_table(
        "portfolio_entries",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("entry_type", sa.String(50), nullable=False),  # project, achievement, artifact
        sa.Column("subject", sa.String(100), nullable=True),
        sa.Column("grade_level", sa.Integer, nullable=True),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("attachments", postgresql.JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("tags", postgresql.ARRAY(sa.String), nullable=False, server_default=sa.text("ARRAY[]::varchar[]")),
        sa.Column("is_published", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── student_research_projects ─────────────────────────────
    op.create_table(
        "student_research_projects",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("topic", sa.String(255), nullable=False),
        sa.Column("hypothesis", sa.Text, nullable=True),
        sa.Column("methodology", sa.Text, nullable=True),
        sa.Column("findings", sa.Text, nullable=True),
        sa.Column("conclusion", sa.Text, nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="draft"),
        sa.Column("subject", sa.String(100), nullable=True),
        sa.Column("references", postgresql.JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("feedback", postgresql.JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── deep_work_sessions ───────────────────────────────────
    op.create_table(
        "deep_work_sessions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("learning_sessions.id"),
            nullable=True,
        ),
        sa.Column("focus_topic", sa.String(255), nullable=False),
        sa.Column("planned_duration_minutes", sa.Integer, nullable=False, server_default=sa.text("25")),
        sa.Column("actual_duration_minutes", sa.Integer, nullable=True),
        sa.Column("interruptions_count", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("focus_score", sa.Float, nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("completed", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── user_learning_protocols ───────────────────────────────
    op.create_table(
        "user_learning_protocols",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("protocol_name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("settings", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("effectiveness_score", sa.Float, nullable=True),
        sa.Column("generated_by_agent", sa.String(50), nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # ── collective_metrics ───────────────────────────────────
    op.create_table(
        "collective_metrics",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column("metric_name", sa.String(255), nullable=False, index=True),
        sa.Column("metric_type", sa.String(50), nullable=False),  # aggregate, trend, benchmark
        sa.Column("subject", sa.String(100), nullable=True),
        sa.Column("grade_level", sa.Integer, nullable=True),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("sample_size", sa.Integer, nullable=False, server_default=sa.text("0")),
        sa.Column("time_period", sa.String(50), nullable=True),  # daily, weekly, monthly
        sa.Column("breakdown", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
    )
    op.create_index(
        "ix_collective_metrics_name_period",
        "collective_metrics",
        ["metric_name", "time_period"],
    )

    # ── refresh_tokens (for token revocation) ────────────────
    op.create_table(
        "refresh_tokens",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("token_hash", sa.String(255), nullable=False, unique=True),
        sa.Column("is_revoked", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_refresh_token_hash", "refresh_tokens", ["token_hash"])


def downgrade() -> None:
    """Drop all Phase 2-3 tables."""
    op.drop_table("refresh_tokens")
    op.drop_table("collective_metrics")
    op.drop_table("user_learning_protocols")
    op.drop_table("deep_work_sessions")
    op.drop_table("student_research_projects")
    op.drop_table("portfolio_entries")
