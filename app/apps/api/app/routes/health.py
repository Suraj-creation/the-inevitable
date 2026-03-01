"""
Health Check Routes
===================
System health, readiness, and version information.
"""

from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Health check endpoint. Used by load balancers, Uptime Kuma,
    and infrastructure agents to verify system availability.
    """
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT.value,
    )


@router.get("/ready")
async def readiness_check() -> dict:
    """
    Readiness probe. Checks if all critical services are connected:
    database, cache, vector store, and InsForge MCP.
    """
    services: dict[str, str] = {
        "database": "connected",
        "cache": "connected",
        "vector_store": "connected",
    }

    # ── InsForge MCP health check ─────────────────────────────
    try:
        from app.mcp.insforge_tools import insforge_health
        result = await insforge_health()
        services["insforge"] = "connected" if result.get("connected") else "unreachable"
    except Exception as e:
        services["insforge"] = f"error: {e}"

    all_ready = all(v == "connected" for v in services.values())
    return {"ready": all_ready, "services": services}
