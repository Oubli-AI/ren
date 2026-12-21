"""Live -> Chat takeover: finish a Live thread's pending work on the cloud browser.

When a Live socket ends while the agent still owes work -- the app quit, the window closed, the
user signed out, the tunnel dropped, or the Live session itself failed -- the thread does not die
with it. The Live ``BidiAgent`` wrote the thread natively (``SnapshotSessionManager``, every message),
so a Chat ``Agent`` constructed on the **same** ``session_id`` + ``thread_agent_id`` restores it
natively and continues. This module is only the trigger: it decides whether work is pending and
makes one call into the existing server-owned runtime (``PanelRuntimeManager.start``), pinned to the
cloud browser because the user's browser is, by definition, no longer reachable. Everything after
that is the normal Chat run: native session restore, ``ContextOffloader`` plus
``SummarizingConversationManager``, the
same tools, and the run is visible later in the thread like any other.

NOT NATIVE: only the decision + the ``start`` call. The SDK has no cross-agent handoff primitive;
sharing ``session_id``/``agent_id`` is its only mechanism, and it is the one used here.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

#: The user message the takeover run starts with. It is a durable message in the thread, so the
#: user sees exactly when and why the hand-off happened when they open the thread later.
TAKEOVER_PROMPT = (
    "[handoff] The Live session that was working on this thread ended before the work finished "
    "({reason}). You are the same assistant continuing the same thread on the cloud browser; the "
    "user's own browser is no longer reachable, so any page you need must be opened again here. "
    "Scope: the user's last request in this thread. Finish that pending work, then stop "
    "with a short summary of what was completed and anything the user still needs to do. Leave "
    "new research and tasks from memory or earlier threads for later, since the user isn't here to steer. "
    "This run is unattended and nobody can answer ask_user, so make the reasonable choice and say so in "
    "your summary. When a tool fails, report the failure in your summary (Oubli's fixer investigates "
    "failures on its own and the user decides later in the panel)."
)


_TERMINAL_LIVE_TOOLS: frozenset[str] = frozenset({"end_conversation", "finish_observation"})


def _tool_names_by_id(messages: list[dict[str, Any]]) -> dict[str, str]:
    names: dict[str, str] = {}
    for message in messages:
        for block in message.get("content") or []:
            if not isinstance(block, dict):
                continue
            tool_use = block.get("toolUse")
            if isinstance(tool_use, dict):
                call_id = tool_use.get("toolUseId")
                name = tool_use.get("name")
                if isinstance(call_id, str) and isinstance(name, str):
                    names[call_id] = name
    return names


def pending_work(messages: list[dict[str, Any]]) -> bool:
    """True only when the thread's last recorded step is genuine interrupted tool work.

    Plain user speech or transcripts never trigger a cloud takeover. Terminal Live tools
    (``end_conversation``, ``finish_observation``) are also excluded.
    """
    if not messages:
        return False
    last = messages[-1]
    role, content = last.get("role"), last.get("content") or []
    bidi_meta = ((last.get("metadata") or {}).get("custom") or {}).get("bidi") or {}
    if role == "user":
        if bidi_meta.get("kind") not in ("tool_dispatch", "tool_result"):
            return False
        names_by_id = _tool_names_by_id(messages)
        result_names: set[str] = set()
        for block in content:
            if not isinstance(block, dict):
                continue
            tool_result = block.get("toolResult")
            if isinstance(tool_result, dict):
                call_id = tool_result.get("toolUseId")
                if isinstance(call_id, str) and call_id in names_by_id:
                    result_names.add(names_by_id[call_id])
        if result_names and result_names <= _TERMINAL_LIVE_TOOLS:
            return False
        return True
    kinds = {next(iter(block), None) for block in content if isinstance(block, dict)}
    if "toolUse" in kinds and "text" not in kinds:
        tool_names = {
            block["toolUse"].get("name")
            for block in content
            if isinstance(block, dict) and isinstance(block.get("toolUse"), dict)
        }
        if tool_names and tool_names <= _TERMINAL_LIVE_TOOLS:
            return False
        return True
    return False


def takeover_selection(destination: str, provider: str, model_id: str, browser: str = "cloud") -> dict[str, Any]:
    """The runtime selection for the takeover run: the thread's Chat defaults, pinned to ``browser``."""
    return {"destination": destination, "provider": provider, "model_id": model_id,
            "reasoning_effort": None, "browser": browser}


async def start_takeover(manager: Any, *, user_id: str, session_id: str, destination: str, provider: str,
                         model_id: str, reason: str, options: dict[str, Any] | None = None) -> Any:
    """Hand the thread to a server-owned Chat run on the cloud browser; returns the ``SessionRun``.

    Raises whatever ``PanelRuntimeManager.start`` raises (e.g. ``RuntimeConflict`` when the thread
    already has a reserved run); callers log and move on -- the thread is intact either way.
    """
    prompt = TAKEOVER_PROMPT.format(reason=reason)
    logger.info("session=<%s> | live takeover | reason=<%s>", session_id, reason)
    return await manager.start(
        user_id, session_id, prompt, action="message",
        selection=takeover_selection(destination, provider, model_id), options=options,
    )
