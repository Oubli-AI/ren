"""FastAPI endpoints for the native MCP Apps host bridge.

Loopback-only: never expose directly without token gating (Caddy proxies
``/mcp-apps/*`` through ``ren:8766`` loopback, where Oubli checks its pass, ``core/server_pass.py``).
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from agent.api.core.mcp_apps import McpAppError, get_mcp_app_registry


def require_loopback(request: Request) -> None:
    """Reject any non-loopback caller with HTTP 403."""
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost", "testclient"):
        raise HTTPException(status_code=403, detail="mcp-apps is a loopback-only surface")


router = APIRouter(prefix="/mcp-apps", tags=["mcp-apps"], dependencies=[Depends(require_loopback)])


class McpAppToolCallRequest(BaseModel):
    server: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)


@router.get("/status")
async def mcp_apps_status() -> dict[str, Any]:
    return get_mcp_app_registry().status()


@router.get("/resource")
async def mcp_apps_resource(
    server: Annotated[str, Query(min_length=1)],
    uri: Annotated[str, Query(min_length=1)],
) -> dict[str, Any]:
    try:
        return await get_mcp_app_registry().read_resource(server, uri)
    except McpAppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/call-tool")
async def mcp_apps_call_tool(body: McpAppToolCallRequest) -> dict[str, Any]:
    try:
        return await get_mcp_app_registry().call_tool(body.server, body.name, body.arguments)
    except McpAppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
