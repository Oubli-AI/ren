"""Long pages Oubli desktop's browser tools read, kept on Oubli's hub for the agents' file tools there. Loopback only.

``PUT /pages/{conversation}/{name}`` (the page's markdown as the body) and ``DELETE`` pass to the hub's same path
(Oubli mobile's ``deploy/vm/hub/app.py``), which keeps the page in the agents' folder on the server until the agent says it
is done with it. Electron's main process (``electron/agent-browser.ts``) calls these; the hub's URL and token are the
backend's (``REN_HUB_URL``, ``REN_HUB_TOKEN``).
"""

from __future__ import annotations

import re

from fastapi import APIRouter, HTTPException, Request, Response

from agent.api.core import ren_mcp
from agent.api.core.provider_clients import shared_http_client

router = APIRouter()


@router.api_route("/pages/{conversation}/{name}", methods=["PUT", "DELETE"])
async def page(conversation: str, name: str, request: Request) -> Response:
    url = ren_mcp.hub_url()
    if url is None:
        raise HTTPException(503, "Oubli desktop isn't joined to Oubli's hub (REN_HUB_URL).")
    answer = await shared_http_client().request(
        request.method, f"{re.sub(r'^ws', 'http', url, count=1)}/pages/{conversation}/{name}", content=await request.body(),
        headers={"Authorization": f"Bearer {ren_mcp.hub_token()}"})
    return Response(status_code=answer.status_code)
