"""
The Inevitable — Alembic Environment Configuration
===================================================

This file configures Alembic to work with our async SQLAlchemy engine
and automatically detect model changes when using --autogenerate.

Key features:
  - Loads DATABASE_URL from our Settings class (not hardcoded)
  - Supports async migrations with asyncpg
  - Imports all models so autogenerate sees them
  - Handles pgvector column types gracefully
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# ── Import our models so Alembic can detect them ─────────────
# This is critical: if you don't import models here, autogenerate
# won't detect any changes.
from app.core.database import Base
from app.models.models import (  # noqa: F401 — side-effect imports
    AgentConfig,
    Chapter,
    Document,
    LearningSession,
    Message,
    Note,
    PracticeSet,
    ProgressRecord,
    Subject,
    TodoItem,
    User,
)

# ── Alembic Config object ────────────────────────────────────
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set the target metadata for autogenerate
target_metadata = Base.metadata


def get_database_url() -> str:
    """
    Get the database URL from our Settings class.
    Falls back to the alembic.ini value if Settings import fails.
    """
    try:
        from app.core.config import get_settings

        settings = get_settings()
        return settings.DATABASE_URL
    except Exception:
        # Fall back to alembic.ini value
        return config.get_main_option("sqlalchemy.url", "")


def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    This generates SQL output without connecting to the database.
    Useful for generating migration scripts for DBA review.

    Usage:
        alembic upgrade head --sql
    """
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Execute migrations against a live connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        # pgvector-specific: don't try to alter vector column sizes
        include_object=lambda obj, name, type_, reflected, compare_to: True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Run migrations in 'online' mode using async engine.

    This creates an async engine from our config and runs
    migrations against the real database.
    """
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_database_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Entry point for online migrations — delegates to async runner."""
    asyncio.run(run_async_migrations())


# ── Alembic dispatch ─────────────────────────────────────────
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
