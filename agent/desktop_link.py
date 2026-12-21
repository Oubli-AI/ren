"""Oubli desktop on Oubli's hub while Oubli itself runs on the server: ``python -m agent.desktop_link``.

Oubli.app starts it from the checkout it was built from (``electron/main.ts``). It serves Oubli desktop's MCP server
(``core/ren_mcp.py``: the desktop browser's tabs, and ``ask_ren`` and the thread tools, which call Oubli's API on the
server) on the hub's ``/attach/desktop`` socket, the way the phone attaches. It runs no agent, shell or file tool; the
server's Oubli reaches the browser at the hub's ``/desktop/mcp``.

Environment (the checkout's ``.env``): ``REN_HUB_URL``, ``REN_HUB_TOKEN`` and ``VITE_API_BASE_URL``, Oubli's API on the
server, which takes the hub's token as ``X-Ren-Token``.

Oubli.app holds this process's standard input open as a pipe and never writes to it. The pipe closes when Oubli.app is
gone, however it went (quit, crash, force quit, replaced), and the link exits with it, so no link outlives its window.
"""

from __future__ import annotations

import asyncio
import os
import sys
import threading

from agent.api.core import config  # noqa: F401 - loads the checkout's .env before the hub is read
from agent.api.core.ren_mcp import attach_to_hub, create_ren_mcp, hub_token, hub_url


def _exit_with_app() -> None:
    sys.stdin.buffer.read()
    os._exit(0)


def main() -> None:
    url = hub_url()
    if url is None:
        raise SystemExit("REN_HUB_URL is not set")
    threading.Thread(target=_exit_with_app, daemon=True).start()
    server = create_ren_mcp(os.environ["VITE_API_BASE_URL"].rstrip("/"), headers={"X-Ren-Token": hub_token()})
    asyncio.run(attach_to_hub(server, url, hub_token()))


if __name__ == "__main__":
    main()
