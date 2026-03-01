"""
The Inevitable — Database Engine & Session Management
=====================================================

Async SQLAlchemy engine with pgvector support. Every database operation
is agent-interceptable through the middleware pipeline.

Architecture Law #1: Everything Is an API — the database is no exception.
Agents can propose schema changes, run queries, and trigger migrations.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass

from app.core.config import get_settings


class Base(DeclarativeBase, MappedAsDataclass):
    """
    Base class for all SQLAlchemy models.
    Uses MappedAsDataclass for cleaner model definitions with type hints.
    """

    pass


def create_engine() -> AsyncEngine:
    """Create the async database engine with pgvector and connection pooling."""
    settings = get_settings()

    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_pre_ping=True,
        pool_recycle=3600,
    )

    return engine


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create the session factory bound to the engine."""
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


# Module-level engine and session factory — initialized once at startup
engine = create_engine()
async_session_factory = create_session_factory(engine)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields a database session.
    Automatically commits on success, rolls back on error.

    Usage in route:
        @router.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """
    Initialize the database — create tables and enable pgvector extension.
    Called once at application startup.
    """
    async with engine.begin() as conn:
        # Enable pgvector extension for vector similarity search
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        # Create all tables defined by models that inherit from Base
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Dispose of the engine connection pool gracefully."""
    await engine.dispose()
