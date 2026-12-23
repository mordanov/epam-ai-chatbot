"""Liveness has no dependencies. Readiness checks the database and reports MCP providers."""

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_mcp_manager
from app.db import ping
from app.mcp.manager import McpManager

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def ready(
    response: Response, mcp: McpManager | None = Depends(get_mcp_manager)
) -> dict[str, object]:
    database_ok = await ping()
    if not database_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    # Provider outages degrade features but do not make the app unready (FR-08).
    return {
        "status": "ok" if database_ok else "unavailable",
        "database": "ok" if database_ok else "unavailable",
        "providers": mcp.status() if mcp else {},
    }
