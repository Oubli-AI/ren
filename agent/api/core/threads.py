"""Threads: the Supabase read model of a user's native Strands sessions.

The source of truth is the SDK snapshot (``SnapshotSessionManager`` under the user's storage). This
module projects ``agent.messages`` into ``public.threads`` / ``public.thread_messages``
(``supabase/migrations/014_threads.sql``) asynchronously off the chat hot path, using incremental
append-only inserts when earlier messages are unchanged and falling back to a writer-preserving full
sync after compaction or takeover so both Chat ``Agent`` and Live ``BidiAgent`` land in the same
thread. Guests (non-UUID ``user_id``) are never projected: Supabase RLS keys rows by ``auth.users``.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import uuid
from typing import Any, Literal

from strands.hooks.events import AfterInvocationEvent, MessageAddedEvent, MessageUpdatedEvent
from strands.hooks.registry import HookRegistry

from agent.api.core.panel_tools import serializable_event

logger = logging.getLogger(__name__)

AgentKind = Literal["chat", "live"]
MessageKind = Literal["user_prompt", "assistant_output", "reasoning", "tool_call", "tool_result"]

_inflight_projections: set[asyncio.Task[None]] = set()


async def flush_all_projections() -> None:
    """Await any in-flight background thread projection tasks before server shutdown."""
    pending = tuple(_inflight_projections)
    if pending:
        await asyncio.gather(*pending, return_exceptions=True)


def owner_uuid(user_id: str) -> str | None:
    """A signed-in Supabase user id, or None for guests (``default``, ``guest:*``, ``dev-user``)."""
    try:
        return str(uuid.UUID(user_id))
    except (TypeError, ValueError):
        return None


def message_rows(messages: list[dict[str, Any]], agent: AgentKind) -> list[dict[str, Any]]:
    """Flatten native ``agent.messages`` into ordered rows: one per (seq, kind)."""
    rows: list[dict[str, Any]] = []
    for seq, message in enumerate(messages):
        role = message.get("role")
        if role not in ("user", "assistant"):
            continue
        by_kind: dict[str, list[dict[str, Any]]] = {}
        for block in message.get("content") or []:
            if not isinstance(block, dict):
                continue
            if "text" in block:
                kind = "user_prompt" if role == "user" else "assistant_output"
            elif "reasoningContent" in block:
                kind = "reasoning"
            elif "toolUse" in block:
                kind = "tool_call"
            elif "toolResult" in block:
                kind = "tool_result"
            else:
                continue
            by_kind.setdefault(kind, []).append(block)
        for kind, blocks in by_kind.items():
            rows.append({"seq": seq, "role": role, "kind": kind, "agent": agent, "content": serializable_event(blocks)})
    return rows


def _row_digests(rows: list[dict[str, Any]]) -> list[tuple[int, str, str]]:
    return [
        (
            int(row["seq"]),
            str(row["kind"]),
            hashlib.sha256(json.dumps(row["content"], sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        )
        for row in rows
    ]


def thread_title(messages: list[dict[str, Any]]) -> str:
    """First user text line, trimmed to the column limit."""
    from agent.api.core.prompt_attachments import PASTED_PROMPT_INSTRUCTION, parse_attachment_title

    for message in messages:
        if message.get("role") != "user":
            continue
        texts = [block["text"] for block in message.get("content") or []
                 if isinstance(block, dict) and isinstance(block.get("text"), str)]
        for text in texts:
            if text.strip() and not text.startswith("[handoff]"):
                if text.strip().startswith(PASTED_PROMPT_INSTRUCTION):
                    pasted = next((parsed[1] for parsed in map(parse_attachment_title, texts)
                                   if parsed and parsed[0] == "pasted"), None)
                    if pasted:
                        return pasted[:200]
                return text.strip().splitlines()[0][:200]
    return ""


async def project_thread(
    client: Any,
    *,
    owner: str,
    session_id: str,
    destination: str,
    agent: AgentKind,
    browser: str,
    messages: list[dict[str, Any]],
    cached_thread_id: str | None = None,
    cached_digests: list[tuple[int, str, str]] | None = None,
) -> tuple[str, list[tuple[int, str, str]]]:
    """Upsert the thread row and incrementally append (or full-sync on rewrite) its message rows."""
    rows = message_rows(messages, agent)
    digests = _row_digests(rows)

    thread = (await client.table("threads").upsert({
        "owner_id": owner, "session_id": session_id, "destination": destination, "title": thread_title(messages),
        "last_agent": agent, "browser": browser, "message_count": len(messages), "updated_at": "now()",
    }, on_conflict="owner_id,session_id").execute()).data[0]
    thread_id = thread["id"]

    # Fast incremental path: when every previously projected row is unchanged, insert only the newly appended rows.
    if (
        cached_thread_id == thread_id
        and cached_digests is not None
        and len(digests) >= len(cached_digests)
        and digests[: len(cached_digests)] == cached_digests
    ):
        new_rows = rows[len(cached_digests) :]
        if new_rows:
            await client.table("thread_messages").insert(
                [{"thread_id": thread_id, "owner_id": owner, **row} for row in new_rows]
            ).execute()
        return thread_id, digests

    # Full sync path (initial projection, compaction, or Live->Chat takeover): preserve each row's original writer.
    existing = (await client.table("thread_messages").select("seq,kind,agent").eq("thread_id", thread_id).execute()).data
    writers = {(row["seq"], row["kind"]): row["agent"] for row in existing}
    for row in rows:
        row["agent"] = writers.get((row["seq"], row["kind"]), agent)
    await client.table("thread_messages").delete().eq("thread_id", thread_id).execute()
    if rows:
        await client.table("thread_messages").insert(
            [{"thread_id": thread_id, "owner_id": owner, **row} for row in rows]
        ).execute()
    return thread_id, digests


async def list_threads(client: Any, owner: str, *, destination: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    query = client.table("threads").select(
        "id,session_id,destination,title,last_agent,browser,message_count,created_at,updated_at").eq("owner_id", owner)
    if destination:
        query = query.eq("destination", destination)
    return (await query.order("updated_at", desc=True).limit(limit).execute()).data


async def read_thread(client: Any, owner: str, session_id: str) -> dict[str, Any] | None:
    threads = (await client.table("threads").select("*").eq("owner_id", owner).eq("session_id", session_id).limit(1).execute()).data
    if not threads:
        return None
    thread = threads[0]
    rows = (await client.table("thread_messages").select("seq,role,kind,agent,content,created_at")
            .eq("thread_id", thread["id"]).order("seq").execute()).data
    return {**thread, "messages": rows}


class ThreadProjection:
    """Native hook: asynchronously mirror this agent's thread into Supabase off the chat hot path."""

    def __init__(self, *, user_id: str, session_id: str, destination: str, agent: AgentKind, browser: str,
                 client_factory: Any = None, debounce: float = 1.0) -> None:
        self.owner = owner_uuid(user_id)
        self.session_id, self.destination, self.agent, self.browser = session_id, destination, agent, browser
        self._client_factory = client_factory
        self._debounce = debounce
        self._pending: asyncio.Task[None] | None = None
        self._flush_lock = asyncio.Lock()
        self._messages: list[dict[str, Any]] | None = None
        self._last_thread_id: str | None = None
        self._last_digests: list[tuple[int, str, str]] | None = None

    @property
    def enabled(self) -> bool:
        return self.owner is not None

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        if not self.enabled:
            return
        registry.add_callback(MessageAddedEvent, self._on_change)
        registry.add_callback(MessageUpdatedEvent, self._on_change)
        registry.add_callback(AfterInvocationEvent, self._flush_now)
        try:
            from strands.bidi.types.events import BidiAgentStopEvent

            registry.add_callback(BidiAgentStopEvent, self._flush_now)
        except Exception:  # pragma: no cover - bidi events are always present in the pinned SDK
            pass

    async def _client(self) -> Any:
        if self._client_factory is not None:
            return await self._client_factory()
        from agent.api.core.live_music import supabase_client

        return await supabase_client()

    def _spawn(self, coro: Any) -> asyncio.Task[None] | None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            coro.close()
            return None
        task = loop.create_task(coro)
        _inflight_projections.add(task)
        task.add_done_callback(_inflight_projections.discard)
        return task

    def _on_change(self, event: Any) -> None:
        self._messages = list(event.agent.messages)
        if self._pending is None or self._pending.done():
            self._pending = self._spawn(self._later())

    async def _later(self) -> None:
        await asyncio.sleep(self._debounce)
        await self.flush()

    async def _flush_now(self, event: Any) -> None:
        """Schedule an immediate background projection without blocking ``AfterInvocationEvent``."""
        self._messages = list(event.agent.messages)
        if self._pending is not None and not self._pending.done():
            self._pending.cancel()
        self._spawn(self.flush())

    async def flush(self) -> None:
        if not self.enabled or self._messages is None:
            return
        async with self._flush_lock:
            while self._messages is not None:
                messages, self._messages = self._messages, None
                try:
                    client = await self._client()
                    self._last_thread_id, self._last_digests = await project_thread(
                        client,
                        owner=self.owner or "",
                        session_id=self.session_id,
                        destination=self.destination,
                        agent=self.agent,
                        browser=self.browser,
                        messages=messages,
                        cached_thread_id=self._last_thread_id,
                        cached_digests=self._last_digests,
                    )
                except Exception:
                    self._last_thread_id = None
                    self._last_digests = None
                    logger.exception("session=<%s> | thread projection failed", self.session_id)
