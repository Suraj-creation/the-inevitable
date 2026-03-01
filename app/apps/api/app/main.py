"""
The Inevitable — Main FastAPI Application
==========================================

The central nervous system of the backend. This module wires together:
- All API routes with versioned prefixes
- Middleware pipeline (CORS, auth hooks, agent interception, logging)
- Lifespan events (startup/shutdown for DB, Redis, queues)
- Health check and OpenAPI documentation

Architecture Law #1: Everything Is an API.
Architecture Law #3: Everything Is Interceptable.
"""

from __future__ import annotations

import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.core.config import get_settings
from app.core.database import close_db, init_db
from app.routes import auth, chapters, chat, documents, educator, health, notes, practice, progress, prompt_engine, sessions, subjects, user_settings, websocket
from app.routes.document_expand import router as document_expand_router
from app.routes.vision_routes import comm_router, portfolio_router, foundational_router
from app.routes.p2_routes import search_router, metacognition_router, mastery_router, analytics_router, signature_router
from app.routes.p3_routes import (
    deepwork_router, global_edu_router, interdisciplinary_router,
    language_router, research_router, self_router, socio_router, speech_router,
)
from app.services.insforge_service import get_insforge_client

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.
    Startup: Initialize DB, Redis, Vector DB connections.
    Shutdown: Gracefully close all connections.
    """
    settings = get_settings()
    logger.info(
        "Starting The Inevitable API",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT.value,
    )

    # ── Startup ──────────────────────────────────────────────
    await init_db()
    logger.info("Database initialized with pgvector extension")

    # Initialize InsForge BaaS (if configured)
    insforge = get_insforge_client()
    if insforge.is_configured:
        await insforge._ensure_init()
        logger.info("InsForge BaaS client initialized")
    else:
        logger.info("InsForge BaaS not configured — using local services")

    # Initialize Collective Intelligence table
    try:
        from app.core.database import get_async_session
        from app.services.collective_intelligence_service import ensure_collective_metrics_table
        async with get_async_session() as session:
            await ensure_collective_metrics_table(session)
    except Exception as exc:
        logger.warning("collective_intel.init_skipped", reason=str(exc)[:100])

    yield  # Application is running

    # ── Shutdown ─────────────────────────────────────────────
    await close_db()
    logger.info("Database connections closed")

    # Close InsForge client
    insforge = get_insforge_client()
    await insforge.close()
    logger.info("InsForge client closed")
    logger.info("The Inevitable API shut down gracefully")


def create_app() -> FastAPI:
    """
    Application factory. Creates and configures the FastAPI instance.
    This pattern allows creating separate instances for testing.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "The Inevitable — Agentic-First Education Platform API. "
            "Every endpoint is agent-accessible via OpenAPI schema discovery."
        ),
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    # ── Middleware Pipeline ──────────────────────────────────
    # Order matters: outermost middleware executes first

    # 1. CORS — allow frontend and agent origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 2. Request timing and structured logging
    @app.middleware("http")
    async def logging_middleware(request: Request, call_next) -> Response:
        start_time = time.perf_counter()
        request_id = request.headers.get("X-Request-ID", "")

        response: Response = await call_next(request)

        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            "request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=round(duration_ms, 2),
            request_id=request_id,
        )

        response.headers["X-Request-Duration-Ms"] = str(round(duration_ms, 2))
        return response

    # ── Route Registration ───────────────────────────────────
    api_prefix = settings.API_PREFIX

    # Core
    app.include_router(health.router, tags=["Health"])
    app.include_router(auth.router, prefix=f"{api_prefix}/auth", tags=["Authentication"])

    # Content & Learning
    app.include_router(subjects.router, prefix=f"{api_prefix}/subjects", tags=["Subjects"])
    app.include_router(chapters.router, prefix=f"{api_prefix}/chapters", tags=["Chapters"])
    app.include_router(sessions.router, prefix=f"{api_prefix}/sessions", tags=["Learning Sessions"])
    app.include_router(chat.router, prefix=f"{api_prefix}/chat", tags=["Chat & Agent Interaction"])
    app.include_router(documents.router, prefix=f"{api_prefix}/documents", tags=["Documents & RAG"])
    app.include_router(notes.router, prefix=f"{api_prefix}/notes", tags=["Notes"])
    app.include_router(practice.router, prefix=f"{api_prefix}/practice", tags=["Practice Mode"])
    app.include_router(progress.router, prefix=f"{api_prefix}/progress", tags=["Progress & Analytics"])

    # Educator Mode
    app.include_router(educator.router, prefix=api_prefix, tags=["Educator Mode"])

    # User Settings (API Key, Preferences)
    app.include_router(user_settings.router, prefix=api_prefix, tags=["User Settings"])

    # Prompt Engine (DSP)
    app.include_router(prompt_engine.router, prefix=api_prefix, tags=["Prompt Engine"])

    # Document Intelligence (PDF Select-to-Expand)
    app.include_router(document_expand_router, prefix=api_prefix, tags=["Document Intelligence"])

    # Vision Features (P1)
    app.include_router(comm_router, prefix=api_prefix, tags=["Smart Communication"])
    app.include_router(portfolio_router, prefix=api_prefix, tags=["Portfolio & Vision Storehouse"])
    app.include_router(foundational_router, prefix=api_prefix, tags=["Foundational Courses"])

    # Vision Features (P2)
    app.include_router(search_router, prefix=api_prefix, tags=["Search"])
    app.include_router(metacognition_router, prefix=api_prefix, tags=["Metacognition"])
    app.include_router(mastery_router, prefix=api_prefix, tags=["Mastery Gate"])
    app.include_router(analytics_router, prefix=api_prefix, tags=["Collective Analytics"])
    app.include_router(signature_router, prefix=api_prefix, tags=["Educator Signature"])

    # Vision Features (P3) — Value & Research Agents, Deep Work, Language, Speech, Global Edu
    app.include_router(socio_router, prefix=api_prefix, tags=["Socio-Ethical Agent"])
    app.include_router(research_router, prefix=api_prefix, tags=["Micro-Research Pipeline"])
    app.include_router(interdisciplinary_router, prefix=api_prefix, tags=["Interdisciplinary Connections"])
    app.include_router(language_router, prefix=api_prefix, tags=["Language Learning"])
    app.include_router(deepwork_router, prefix=api_prefix, tags=["Deep Work Training"])
    app.include_router(self_router, prefix=api_prefix, tags=["Self-Understanding Module"])
    app.include_router(speech_router, prefix=api_prefix, tags=["Speech Companion"])
    app.include_router(global_edu_router, prefix=api_prefix, tags=["Global Education Integration"])

    # Realtime
    app.include_router(websocket.router, prefix=f"{api_prefix}/ws", tags=["WebSocket Realtime"])


    return app


# Create the application instance
app = create_app()
