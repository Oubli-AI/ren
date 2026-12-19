"""Ron's second brain, every agent's memory tool and journal, and the dream that consolidates them.

Built as Karpathy's LLM Wiki (https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f): raw sources the
brain reads and never edits (transcripts and the user's saved context), a wiki of linked pages the agents and the
dream write, and a rule page (``wiki/schema.md``); adding material, answering and a checkup; ``wiki/index.md`` and
``wiki/log.md``. Kept as Anthropic documents agent memory: the memory tool
(https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool), every change versioned
(https://platform.claude.com/docs/en/managed-agents/memory), and dreams that write a separate store the user reviews
before it is used (https://platform.claude.com/docs/en/managed-agents/dreams). Strands' ``MemoryManager`` injects
the pages that best match each user turn and carries ``search_memory``, as its docs recommend ("enable both").

Layout, under the user's storage scope (``panel/users/<sha256(user_id)>/``):

* ``memory/brain/<agent>/<topic>.md``: what one agent has learned; ``memory/brain/shared/`` holds what every agent
  should know, ``memory/brain/people/`` one page per person, ``memory/brain/sources/`` one summary per source and
  ``memory/brain/wiki/`` the index, overview, rule page, checkup and log. Every agent reads the whole tree as
  ``/memories`` with its ``memory`` tool and writes only its own folder, during the conversation. Its writes wait in
  the review (``memory/dreams/``) like a dream's, and reach the brain only once the user approves them. Each change
  keeps the page as it read before beside it, as ``.<topic>.<time>.md`` (hidden: never searched or listed).
* ``memory/journal/<agent>/<time>-<note|turn>.md``: what happened since the last dream. Turns come from native
  extraction with no extractor, where the SDK hands each invocation's messages to ``add_messages`` and no model is
  called. A dream moves what it read to ``memory/transcripts/<agent>/``, which is kept: the ground truth a dream
  checks memory against.
* ``memory/dreams/<time>.json``: one version per dream, holding every topic it would change as it read before and
  as the dream wrote it, and the changes agents made with their memory tool since. A version is ``pending`` until the user reviews it; only the topics the user approves reach
  the brain (:func:`apply_dream`), each only if it still reads as it did when the dream ran, and any applied version
  can be undone (:func:`undo_dream`).
* ``memory/brain/dreaming/``: the dreaming agent's own folder, what the user's reviews of its dreams taught it.

Oubli's API is the one dreamer (:func:`run_dreams`): a dream runs once a user has journaled nothing for
``RON_MEMORY_IDLE_SECONDS`` and no earlier dream waits for review. Any process that journals marks the user under
``panel/dreams-pending/``. The brain lives on the one shared storage (the bucket in production) and is searched with
Strands' native ``FileMemoryStore`` and its storage's search strategy.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import posixpath
import re
import time
from collections import defaultdict
from collections.abc import Coroutine, Mapping
from datetime import UTC, datetime
from itertools import groupby
from typing import Any, Final, Literal, NotRequired, TypedDict

from strands import Agent, tool
from strands.memory import MemoryManager
from strands.memory.extraction.model_extractor import _render_message
from strands.memory.extraction.triggers import InvocationTrigger
from strands.memory.extraction.types import ExtractionConfig
from strands.memory.types import (
    AddMessagesContext,
    MemoryEntry,
    MemoryStore,
    Metadata,
    SearchOptions,
)
from strands.models import Model
from strands.storage import Storage
from strands.types.content import Message
from strands.types.tools import AgentTool
from strands.vended_memory_stores.file_memory_store import FileMemoryStore
from strands.vended_memory_stores.file_memory_store.store import _slugify

from agent.api.core import config
from agent.api.core.clock import pacific_clock
from agent.api.core.panel_storage import get_panel_storage, get_user_session_storage

logger = logging.getLogger(__name__)

#: Journal characters per dream call: about 50,000 tokens, inside the 200,000-token window the SDK assumes for a
#: model whose window it does not know.
DREAM_BATCH_CHARS: Final = 200_000
#: Maximum consecutive failed dream attempts before dead-lettering the pending marker.
MAX_DREAM_RETRIES: Final = 5
#: O(1) pointer to the current pending dream version under the user's storage scope.
PENDING_POINTER: Final = "memory/dreams/pending.json"
#: The most a topic file holds, Managed Agents' cap per memory (https://platform.claude.com/docs/en/managed-agents/memory).
TOPIC_BYTES: Final = 100_000
#: Topics the index lists, and the characters it holds: what Claude Code loads of MEMORY.md (200 lines or 25 KB).
INDEX_LINES: Final = 200
INDEX_CHARS: Final = 25_000
#: Characters a ``view`` of a file returns before it asks for ``view_range``, as the memory tool's own description says.
VIEW_CHARS: Final = 16_000
SHARED: Final = "shared"
PEOPLE: Final = "people"
#: One summary page per source (an item the user saved, a document worked through).
SOURCES: Final = "sources"
#: The wiki's own pages, written by the dream (the log by the app): Karpathy's index.md and log.md, the overview,
#: the rule page and the checkup.
WIKI: Final = "wiki"
INDEX: Final = f"{WIKI}/index.md"
LOG: Final = f"{WIKI}/log.md"
SCHEMA: Final = f"{WIKI}/schema.md"
#: The dreaming agent's own folder: what the user's reviews of its dreams taught it.
DREAMING: Final = "dreaming"
PENDING: Final = "panel/dreams-pending"
ROOT: Final = "/memories"
#: What a subagent inherits from its parent: the parent's own brain search and memory tool, the same tools.
INHERITED_TOOLS: Final = ("search_memory", "memory", "journal")

BRAIN_DESCRIPTION: Final = (
    "Long-term memory shared by all of the user's agents: who the user is, their people, projects, preferences "
    "and decisions, and what each agent has learned about doing its work for them."
)
JOURNAL_DESCRIPTION: Final = "This agent's turns and notes since the last dream."
JOURNAL_TOOL: Final = (
    "Your private journal. Pass `entry` to jot down anything worth carrying into later conversations: what the user "
    "wants, likes or rejects, decisions and their reasons, people, projects, open threads, what worked and what did "
    "not. Call it with no entry to read back what you have jotted since it was last filed into long-term memory."
)
MEMORY_TOOL: Final = (
    "Your long-term memory, a wiki of linked markdown pages at /memories that lasts across conversations: "
    "/memories/wiki (index.md lists every page with a one-line summary; overview.md, schema.md on how this memory "
    "is kept, log.md of changes), /memories/shared (what every agent knows about the user), /memories/people (one "
    "page per person), /memories/sources (one summary per source) and one folder per agent. You can read every "
    "file and write only your own folder, {own}, one topic per file named like travel-preferences.md. What you "
    "write waits for the user's approval before it is in memory; until then you read it back as you wrote it. "
    "Viewing a file lists its earlier versions. Commands: view (a directory, or a file with optional view_range [start, end]), "
    "create (path, file_text), str_replace (path, old_str, new_str), insert (path, insert_line, insert_text), "
    "delete (path) and rename (old_path, new_path)."
)

#: Appended to agents that carry :func:`agent_memory`: what memory is for, not rigid rules
#: (https://www.anthropic.com/research/components-of-agent-memory).
MEMORY_PROTOCOL_BODY: Final = """You have a long-term memory: a wiki of linked pages about the people, projects and topics this user cares about, with an index and a log. It's there so you can pick up where earlier conversations left off.

Relevant pages may arrive with a message. When you need more, open /memories/wiki/index.md and follow the links, or use `search_memory`. When an answer rests on your memory, you can mention which pages it came from.

When you learn something worth keeping for a later conversation, write it on the right page in your folder with its date, your name and whether the user confirmed it, like (2026-12-11, panel, confirmed). If it changes an earlier fact, keep both with their dates. Save a good answer as its own page when it would help again.

Use the `journal` for passing notes. Memory work can stay in the background unless the user asks about it."""

MEMORY_PROTOCOL: Final = f"\n\n## Memory\n{MEMORY_PROTOCOL_BODY}"

DREAM_PROMPT: Final = f"""You keep the long-term memory of Oubli, a personal browser with several AI agents. \
While the user is away you add one agent's journal to the memory wiki. Your add_memory calls are what count: the \
user reviews every change before it is used, and nobody reads your reply.

The journal lists the agent's own notes ("note") and the conversations it had ("turn"), oldest first, each under \
its UTC time. It is a raw source: read it and leave it as it is. So are the stores "transcripts" (every earlier \
conversation) and "context" (what the user saved: pages, files, notes).

The wiki is markdown pages in these stores:
- the agent's own store: what this agent needs to do its job better for this user. How the user wants this kind \
of work done, what worked or failed, ongoing work and where it stands.
- brain/shared: what every agent should know about the user. Who they are, their places, preferences, projects, \
decisions and dates.
- brain/people: one page per person in the user's life.
- brain/sources: one summary page per source the journal brings in, such as an item the user saved or a document \
they worked through: its key points and where it came from.
- brain/wiki: index.md, overview.md and schema.md, the rule page, which opens your message. Follow it.

For each source or conversation, update every page it touches; one source often touches several. Then update the \
index: every page as a [[folder/page]] link with a one-line summary, the date it last changed and how many sources \
back it, grouped by kind, within {INDEX_LINES} lines and {INDEX_CHARS:,} characters. Keep overview.md, a short \
picture of the user and what matters to them now, in step with the pages.

Pages that look relevant arrive in a <memory> block, and search_memory reads any other. Each add_memory call is one \
whole page in one store: a markdown heading naming the page on the first line ("# Travel preferences"), a short \
header (kind, updated, sources, tags), then one fact per line. It replaces the page with that heading, so read an \
existing page before you rewrite it and keep every fact that is still true. Reuse an existing heading exactly when \
the facts belong under it. Link related pages with [[folder/page]]. Quote names, numbers and key terms word for \
word. When two pages say the same thing, merge them into one and send the other as only its heading, which deletes \
it.

End every fact with its date, the agent it came from, and "confirmed" when the user said it or a transcript shows \
it, "unconfirmed" when it is inferred: "The user flies from Ogden. (2026-11-20, panel, confirmed)". Check each fact \
you keep or change against the journal and the transcripts. When a new fact disagrees with an old one, keep both \
with their dates, like "Earlier (2026-12-02): X. Now (2026-12-11): Y.", until the user settles it.

Keep what will still be true and useful in a later, unrelated conversation. Write each fact so it stands alone: \
names instead of "he", dates instead of "tomorrow". Greetings, raw tool output, whole pages of copied content, the \
agent's step-by-step progress and guesses don't belong in memory. Where a source has pictures, read its text first, \
then the picture descriptions in the transcript. Passwords, keys and card numbers stay out; the user keeps those \
elsewhere. If the journal holds nothing worth keeping, call nothing."""

CHECKUP_PROMPT: Final = """You keep the long-term memory of Oubli, a personal browser with several AI agents. This \
is the checkup after adding material: look over the whole wiki and propose fixes with add_memory. The user reviews \
every change, so proposing loses nothing.

Look for:
- pages that disagree with each other, and claims a newer source has replaced
- pages nothing links to, and names or topics that come up often with no page of their own
- missing or broken [[folder/page]] links, and pages missing from the index
- pages grown too big to read at a glance, and pages that repeat each other
- pages no conversation in the transcripts has touched since they were written
- whether the wiki has grown larger than its sources (the sizes open your message)

Fix links, merge repeats, and update the index and overview yourself. To propose removing a page, send it as only \
its heading. Write pages as the rule page says: a heading, a short header, one fact per line, each with its date, \
agent and confirmed mark.

Then write the checkup page in brain/wiki ("# Checkup"): what you found and changed, open questions worth asking \
the user, and sources worth finding, such as a web search that would fill a gap. If all is in order, say so there."""

#: The rule page (Karpathy's schema), proposed with the first dream that changes anything; the user and the dream
#: change it like any other page.
SCHEMA_SEED: Final = """# Schema
kind: rule page

This memory is a wiki the user's agents keep together, so each conversation can start where the last ones left off.

Layout
- wiki/index.md lists every page with a one-line summary. Read it first, then the pages it points to.
- wiki/overview.md is a short picture of the user and what matters to them now.
- shared/ holds what every agent should know about the user, people/ one page per person, sources/ one summary per \
source, and each agent's own folder how to do its work for this user.
- wiki/log.md records every change, one line each, newest last. The app writes it.
- wiki/checkup.md holds the latest checkup: what was found, open questions and sources worth finding.

Pages
- One page per subject: a heading, a short header (kind, updated, sources, tags), then one fact per line.
- Each fact ends with its date, the agent that wrote it and whether the user confirmed it.
- Related pages link with [[folder/page]]. Names, numbers and key terms are quoted word for word.
- When facts disagree, both stay with their dates until the user settles it.

Work
- Adding material: the dream reads new conversations and saved items, writes a summary per source, and updates every \
page they touch, the index and the overview. The user approves every change first.
- Answering: read the index, then the pages; mention the pages used; save an answer worth keeping as a page.
- Checkup: after adding material, look for disagreements, stale claims, pages nothing links to, missing pages and \
links, and pages grown too big, and note open questions.

The user can change these rules, and the dream can suggest changes for the user to review."""

FEEDBACK_PROMPT: Final = """The user reviewed the dream of {version}. The topics marked right are now in memory; \
the topics marked wrong were not applied, and memory still reads as it did before that dream. Each line says \
which, with the user's comment:
{items}

For every topic marked wrong, write it again as the comment says, in the store that holds it. Then write in your \
own store (brain/dreaming) what this review teaches you about how this user wants their memory kept, so every \
later dream follows it."""


class TopicChange(TypedDict):
    before: str | None
    after: str | None
    #: The agent that wrote it with its memory tool, and how (create, edit, delete, rename); a dream's own have none.
    agent: NotRequired[str]
    op: NotRequired[str]


class DreamRecord(TypedDict):
    status: Literal["pending", "applied", "dismissed", "undone"]
    topics: dict[str, TopicChange]
    applied: list[str]
    #: The wiki checkup, reviewed on its own after the dream that filed the journals.
    checkup: NotRequired[bool]
    #: Only agents' own memory-tool changes, so approving it runs no checkup.
    agents: NotRequired[bool]


_tasks: set[asyncio.Future[object]] = set()
_marked: dict[str, float] = {}
_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)


def _background(work: Coroutine[object, object, object]) -> None:
    """Run ``work`` without making anyone wait for it; a failure is logged."""
    def done(task: asyncio.Future[object]) -> None:
        _tasks.discard(task)
        if not task.cancelled() and task.exception() is not None:
            logger.warning("memory background work failed: %s", task.exception())

    task = asyncio.ensure_future(work)
    _tasks.add(task)
    task.add_done_callback(done)


def folder(agent: str) -> str:
    """An agent's folder name: its kind for Ron's own agents (``issue:42`` is ``issue``), its name for a specialist."""
    name = _slugify(agent.partition(":")[0])
    if not name:
        raise ValueError(f"agent {agent!r} has no letters or digits to name its memory folder")
    return name


def _brain(user_id: str) -> Storage:
    """Native storage namespace for the user's brain (on the shared bucket in production)."""
    return get_user_session_storage(user_id).namespace("memory/brain")


async def _topics(storage: Storage) -> list[str]:
    """The brain's topic files, ``<folder>/<topic>.md``, sorted."""
    return sorted(key for key in await storage.list("")
                  if key.endswith(".md") and key.count("/") == 1 and not _hidden(key))


async def memory_index(user_id: str) -> str:
    """Every topic in the user's brain as one ``/memories`` path per line, up to :data:`INDEX_LINES` and
    :data:`INDEX_CHARS` (the dreaming agent's own folder left out), or an empty string for an empty brain."""
    paths = [f"{ROOT}/{key}" for key in await _topics(_brain(user_id)) if not key.startswith(f"{DREAMING}/")]
    lines: list[str] = []
    for path in paths[:INDEX_LINES]:
        if sum(map(len, lines)) + len(path) + 3 > INDEX_CHARS:
            break
        lines.append(f"- {path}")
    if len(lines) < len(paths):
        lines.append(f"... and {len(paths) - len(lines)} more: view {ROOT} to see them all.")
    return "\n".join(lines)


def _hidden(key: str) -> bool:
    return key.rsplit("/", 1)[-1].startswith(".")


async def log_change(storage: Storage, *events: str) -> None:
    """Add one line per event to ``wiki/log.md`` in the brain ``storage``, never rewriting what is there."""
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    old = (await storage.read(LOG) or b"# Log\n").decode("utf-8", "replace")
    await storage.write(LOG, (old + "".join(f"\n## [{day}] {event}" for event in events)).encode("utf-8"))


async def _waiting_state(user_id: str) -> tuple[tuple[str, DreamRecord] | None, dict[str, str | None]]:
    """The pending dream tuple and its brain-key overlay map, fetched once."""
    found = await pending_dream(user_id)
    waiting = {} if found is None else {key.removeprefix("memory/brain/"): change["after"]
                                        for key, change in found[1]["topics"].items()}
    return found, waiting


async def _waiting(user_id: str) -> dict[str, str | None]:
    """The pages the version waiting for review would change, by brain key, as it would write them."""
    _, waiting = await _waiting_state(user_id)
    return waiting


async def _read(user_id: str, key: str, *, waiting: dict[str, str | None] | None = None) -> bytes | None:
    """A page as the agent that wrote it sees it: as its change waiting for review writes it, else as it reads."""
    overlay = await _waiting(user_id) if waiting is None else waiting
    if key in overlay:
        text = overlay[key]
        return None if text is None else text.encode("utf-8")
    return await _brain(user_id).read(key)


async def _write_pending_pointer(storage: Storage, version: str | None) -> None:
    await storage.write(PENDING_POINTER, json.dumps({"version": version}).encode("utf-8"))


async def _delete_pending_pointer(storage: Storage) -> None:
    await _write_pending_pointer(storage, None)


async def _wait(
    user_id: str,
    agent: str,
    op: str,
    key: str,
    after: bytes | None,
    *,
    found: tuple[str, DreamRecord] | None = None,
    found_loaded: bool = False,
) -> tuple[str, DreamRecord] | None:
    """Put an agent's change to one page in the version waiting for review (a new one when none waits), as the page
    reads now and as the agent wrote it. The version is written anew under a new name each time, never changed in
    place, so a review only ever applies what it showed."""
    storage = get_user_session_storage(user_id)
    current = found if found_loaded else await pending_dream(user_id)
    old, record = current if current is not None else (None, DreamRecord(status="pending", topics={}, applied=[], agents=True))
    full, text = f"memory/brain/{key}", None if after is None else after.decode("utf-8", "replace")
    if full in record["topics"]:
        before = record["topics"][full]["before"]
    else:
        live = await storage.read(full)
        before = None if live is None else live.decode("utf-8", "replace")
    if text == before:
        record["topics"].pop(full, None)
    else:
        record["topics"][full] = TopicChange(before=before, after=text, agent=agent, op=op)
    version = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    result: tuple[str, DreamRecord] | None = None
    if record["topics"]:
        await storage.write(f"memory/dreams/{version}.json", json.dumps(record).encode("utf-8"))
        await _write_pending_pointer(storage, version)
        result = (version, record)
    else:
        await _delete_pending_pointer(storage)
    if old is not None and old != version:
        await storage.delete(f"memory/dreams/{old}.json")
    return result


async def _keep(storage: Storage, key: str) -> None:
    """Keep ``key`` in the brain ``storage`` as it reads now beside it, as ``.<topic>.<time>.md``, before it changes."""
    data = await storage.read(key)
    if data is not None:
        head, _, name = key.rpartition("/")
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        await storage.write(f"{head}/.{name.removesuffix('.md')}.{stamp}.md", data)


async def write_page(storage: Storage, key: str, data: bytes | None) -> None:
    """Change one page in the brain ``storage`` (``None`` deletes it), keeping how it read before."""
    await _keep(storage, key)
    if data is None:
        await storage.delete(key)
    else:
        await storage.write(key, data)


def _path(path: str, agent: str, *, write: bool) -> str:
    """A ``/memories`` path as a key in the brain, validated as the memory tool's docs require: inside
    ``/memories`` after normalizing, and for a write a ``<topic>.md`` file in the agent's own folder."""
    if not path.startswith(ROOT) or ".." in path.split("/") or "%2e" in path.lower() or "\\" in path:
        raise ValueError(f"Error: {path} is outside {ROOT}.")
    key = posixpath.normpath(path)[len(ROOT):].strip("/")
    if posixpath.normpath(path) not in (ROOT, f"{ROOT}/{key}"):
        raise ValueError(f"Error: {path} is outside {ROOT}.")
    if write:
        parts = key.split("/")
        if parts[0] != agent or agent == WIKI:
            raise ValueError(f"Error: {path} is read-only. You write only {ROOT}/{agent}.")
        if len(parts) != 2 or not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.md", parts[1]):
            raise ValueError(f"Error: name a memory file like {ROOT}/{agent}/travel-preferences.md.")
    return key


def _sized(text: str) -> bytes:
    data = text.encode("utf-8")
    if len(data) > TOPIC_BYTES:
        raise ValueError(f"Error: a memory file holds at most {TOPIC_BYTES // 1000} kB. Split it into smaller topics.")
    return data


async def memory_command(user_id: str, agent: str, command: str, path: str = "", *, file_text: str | None = None,
                         view_range: list[int] | None = None, old_str: str | None = None, new_str: str | None = None,
                         insert_line: int | None = None, insert_text: str | None = None, old_path: str = "",
                         new_path: str = "") -> str:
    """One command of the memory tool, with the results its docs specify. A failure raises ``ValueError``."""
    storage = _brain(user_id)
    if command == "view":
        key = _path(path, agent, write=False)
        waiting = await _waiting(user_id)
        topics = sorted({*await _topics(storage), *(page for page, text in waiting.items() if text is not None)}
                        - {page for page, text in waiting.items() if text is None})
        if not key or f"{key}/" in {f"{topic.split('/')[0]}/" for topic in topics}:
            shown = [topic for topic in topics if not key or topic.startswith(f"{key}/")]
            folders = sorted({topic.split("/")[0] for topic in shown}) if not key else []
            listing = [f"{ROOT}/{name}" for name in folders] + [f"{ROOT}/{topic}" for topic in shown]
            return (f"Here're the files and directories up to 2 levels deep in {path}, excluding hidden items:\n"
                    + "\n".join(sorted(listing)))
        data = await _read(user_id, key, waiting=waiting) if key.endswith(".md") else None
        if data is None:
            if key.count("/") == 0:
                return f"Here're the files and directories up to 2 levels deep in {path}, excluding hidden items:\n"
            raise ValueError(f"The path {path} does not exist. Please provide a valid path.")
        lines = data.decode("utf-8", "replace").split("\n")
        start, end = (view_range[0], view_range[1]) if view_range and len(view_range) == 2 else (1, len(lines))
        end = len(lines) if end == -1 else end
        if not 1 <= start <= max(end, 1) <= len(lines):
            raise ValueError(f"Error: Invalid `view_range` parameter: {view_range}. It should be within [1, {len(lines)}].")
        numbered = "\n".join(f"{number:>6}\t{line}" for number, line in enumerate(lines[start - 1:end], start))
        if len(numbered) > VIEW_CHARS:
            numbered = numbered[:VIEW_CHARS] + "\n... (truncated: use view_range to read the rest)"
        head, _, name = key.rpartition("/")
        earlier = sorted(f"{ROOT}/{version}" for version in await storage.list(f"{head}/")
                         if version.startswith(f"{head}/.{name.removesuffix('.md')}.") and version.endswith(".md"))
        versions = f"\nEarlier versions, oldest first: {', '.join(earlier)}" if earlier else ""
        waits = "\n(Waiting for the user's approval: memory does not hold this yet.)" if key in waiting else ""
        return f"Here's the content of {path} with line numbers:\n{numbered}{versions}{waits}"
    async with _locks[user_id]:
        found, waiting = await _waiting_state(user_id)
        if command == "create":
            key = _path(path, agent, write=True)
            if await _read(user_id, key, waiting=waiting) is not None:
                raise ValueError(f"Error: File {path} already exists")
            await _wait(user_id, agent, "create", key, _sized(file_text or ""), found=found, found_loaded=True)
            return f"File created at {path}. It waits for the user's approval before it is in memory."
        if command in ("str_replace", "insert"):
            key = _path(path, agent, write=True)
            data = await _read(user_id, key, waiting=waiting)
            if data is None:
                raise ValueError(f"Error: The path {path} does not exist")
            text = data.decode("utf-8", "replace")
            if command == "str_replace":
                found_count = text.count(old_str) if old_str else 0
                if not old_str or found_count == 0:
                    raise ValueError(f"No replacement was performed, old_str `{old_str}` did not appear verbatim in {path}.")
                if found_count > 1:
                    lines = [str(number) for number, line in enumerate(text.split("\n"), 1) if old_str in line]
                    raise ValueError(f"No replacement was performed. Multiple occurrences of old_str `{old_str}` in "
                                     f"lines: {', '.join(lines)}. Please ensure it is unique")
                await _wait(user_id, agent, "edit", key, _sized(text.replace(old_str, new_str or "", 1)),
                            found=found, found_loaded=True)
                return "The memory file has been edited. The edit waits for the user's approval before it is in memory."
            lines = text.split("\n")
            if insert_line is None or not 0 <= insert_line <= len(lines):
                raise ValueError(f"Error: Invalid `insert_line` parameter: {insert_line}. It should be within the range "
                                 f"of lines of the file: [0, {len(lines)}]")
            lines[insert_line:insert_line] = (insert_text or "").split("\n")
            await _wait(user_id, agent, "edit", key, _sized("\n".join(lines)), found=found, found_loaded=True)
            return f"The file {path} has been edited. The edit waits for the user's approval before it is in memory."
        if command == "delete":
            key = _path(path, agent, write=True)
            if await _read(user_id, key, waiting=waiting) is None:
                raise ValueError(f"Error: The path {path} does not exist")
            await _wait(user_id, agent, "delete", key, None, found=found, found_loaded=True)
            return f"Deleted {path}. The deletion waits for the user's approval."
        if command == "rename":
            old, new = _path(old_path, agent, write=True), _path(new_path, agent, write=True)
            data = await _read(user_id, old, waiting=waiting)
            if data is None:
                raise ValueError(f"Error: The path {old_path} does not exist")
            if await _read(user_id, new, waiting=waiting) is not None:
                raise ValueError(f"Error: The destination {new_path} already exists")
            updated = await _wait(user_id, agent, "rename", new, data, found=found, found_loaded=True)
            await _wait(user_id, agent, "rename", old, None, found=updated, found_loaded=True)
            return f"Renamed {old_path} to {new_path}. The rename waits for the user's approval."
    raise ValueError(f"Error: unknown command {command!r}.")


def memory_tool(user_id: str, agent: str) -> AgentTool:
    """The memory tool over the user's brain, writing only ``agent``'s folder."""

    @tool(name="memory", description=MEMORY_TOOL.format(own=f"{ROOT}/{agent}"))
    async def memory(command: Literal["view", "create", "str_replace", "insert", "delete", "rename"], path: str = "",
                     file_text: str | None = None, view_range: list[int] | None = None, old_str: str | None = None,
                     new_str: str | None = None, insert_line: int | None = None, insert_text: str | None = None,
                     old_path: str = "", new_path: str = "") -> str:
        """View and edit your long-term memory.

        Args:
            command: view, create, str_replace, insert, delete or rename.
            path: The file or directory, starting with /memories.
            file_text: The new file's content (create).
            view_range: The lines to view, [start, end], end -1 for the last line (view of a file).
            old_str: The exact text to replace, appearing once (str_replace).
            new_str: Its replacement (str_replace).
            insert_line: The line to insert after, 0 for the top (insert).
            insert_text: The text to insert (insert).
            old_path: The file to rename (rename).
            new_path: Its new path (rename).
        """
        return await memory_command(user_id, agent, command, path, file_text=file_text, view_range=view_range,
                                    old_str=old_str, new_str=new_str, insert_line=insert_line,
                                    insert_text=insert_text, old_path=old_path, new_path=new_path)

    return memory


class Brain(FileMemoryStore):
    """The whole brain for one agent: searched natively via local BM25/keyword storage (the log left out, since it
    only lists changes), and carrying the agent's memory tool."""

    def __init__(self, user_id: str, agent: str) -> None:
        super().__init__(name="brain", description=BRAIN_DESCRIPTION, storage=get_user_session_storage(user_id), writable=False)
        self._user_id, self._agent = user_id, agent

    async def search(self, query: str, options: SearchOptions | None = None) -> list[MemoryEntry]:
        return [entry for entry in await super().search(query, options) if (entry.metadata or {}).get("path") != LOG]

    def get_tools(self) -> list[AgentTool]:
        return [memory_tool(self._user_id, self._agent)]


class Journal(FileMemoryStore):
    """One agent's turns and notes, kept until the next dream files them."""

    def __init__(self, user_id: str, agent: str) -> None:
        super().__init__(name=f"journal/{agent}", description=JOURNAL_DESCRIPTION,
                         storage=get_user_session_storage(user_id))
        # No extractor: the SDK hands each invocation's messages to add_messages and calls no model.
        self.extraction = ExtractionConfig(trigger=InvocationTrigger())
        self._user_id = user_id

    async def add(self, content: str, metadata: Metadata | None = None) -> str:
        """Keep one entry (a note unless ``metadata`` says ``kind``) and mark the user for a dream."""
        kind = (metadata or {}).get("kind", "note")
        key = f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%S%f')}-{kind}.md"
        await self._storage.write(key, content.encode("utf-8"))
        _mark_pending(self._user_id)
        return key

    async def add_messages(self, messages: list[Message], context: AddMessagesContext | None = None) -> str:
        return await self.add("\n".join(_render_message(message) for message in messages), {"kind": "turn"})

    async def search(self, query: str, options: SearchOptions | None = None) -> list[MemoryEntry]:
        """Nothing: a turn must never be injected back into the conversation it came from."""
        return []

    async def notes(self) -> str:
        keys = sorted(key for key in await self._storage.list("") if key.endswith("-note.md"))
        texts = await asyncio.gather(*(self._storage.read(key) for key in keys))
        return "\n".join(f"- {text.decode('utf-8', 'replace')}" for text in texts if text)

    async def jot(self, entry: str) -> str:
        """The journal tool: keep ``entry``, or read the notes back when it is empty."""
        if entry.strip():
            await self.add(entry.strip())
            return "Noted."
        return await self.notes() or "Nothing jotted yet."

    def get_tools(self) -> list[AgentTool]:
        @tool(name="journal", description=JOURNAL_TOOL)
        async def journal(entry: str = "") -> str:
            """Write to or read the journal.

            Args:
                entry: What to jot down. Leave empty to read the journal back.
            """
            return await self.jot(entry)

        return [journal]


def agent_memory(user_id: str, agent: str) -> list[MemoryStore]:
    """What every agent carries: the whole brain with its memory tool, and its own journal."""
    name = folder(agent)
    return [Brain(user_id, name), Journal(user_id, name)]


def brain_memory(user_id: str, agent: str, stores: list[MemoryStore] | None = None) -> MemoryManager:
    """The SDK's ``MemoryManager`` over :func:`agent_memory` and ``stores``, with its default injection (the brain
    first, as the injection fills its entries in store order)."""
    return MemoryManager(stores=[*agent_memory(user_id, agent), *(stores or [])])


def agent_memory_tools(user_id: str, agent: str) -> list[AgentTool]:
    """``search_memory``, ``memory`` and ``journal`` over :func:`agent_memory`, for an agent that takes no plugins."""
    return MemoryManager(stores=agent_memory(user_id, agent), injection=False).tools


async def index_block(user_id: str) -> str:
    """The ``<memory_index>`` block for the prompt of an agent that takes no plugins and so gets no injection: the
    wiki's index, or the list of every page until the first dream writes one; an empty string for an empty brain."""
    data = await _brain(user_id).read(INDEX)
    index = data.decode("utf-8", "replace") if data is not None else await memory_index(user_id)
    return ("<memory_index>\nEvery page in your long-term memory. Open one with the memory tool's view command, or "
            f"find one by meaning with search_memory.\n{index}\n</memory_index>") if index else ""


def inherited_memory(tools: Mapping[str, AgentTool]) -> list[AgentTool]:
    """A subagent's memory: its parent's own ``search_memory``, ``memory`` and ``journal`` among ``tools``."""
    return [tools[name] for name in INHERITED_TOOLS if name in tools]


class Proposal(FileMemoryStore):
    """One brain folder as a dream sees it: the live topics with the dream's own changes over them. ``add`` writes
    a whole topic into the dream's changes, never into the brain."""

    def __init__(self, user_id: str, agent: str, changes: dict[str, str | None]) -> None:
        super().__init__(name=f"brain/{agent}", storage=get_user_session_storage(user_id), description=(
            "What every agent should know about the user." if agent == SHARED
            else "One file per person in the user's life." if agent == PEOPLE
            else "One summary page per source." if agent == SOURCES
            else "The wiki's index, overview, rule page and checkup." if agent == WIKI
            else f"What the {agent} agent has learned about doing its work for the user."))
        self._changes = changes
        self._read: set[str] = set()

    def _full(self, key: str) -> str:
        return f"memory/{self.name}/{key}"

    async def search(self, query: str, options: SearchOptions | None = None) -> list[MemoryEntry]:
        """Nothing: ``BrainOverlayStore`` searches the whole brain with pending changes overlaid once."""
        return []

    def mark_read(self, key: str) -> None:
        self._read.add(key)

    async def add(self, content: str, metadata: Metadata | None = None) -> str:
        heading, _, body = content.strip().partition("\n")
        key = f"{_slugify(heading.lstrip('# '))}.md"
        if key == ".md":
            raise ValueError("The first line must be a markdown heading that names the topic.")
        full = self._full(key)
        if full == f"memory/brain/{LOG}":
            raise ValueError("The log is written by the app. Leave it as it is.")
        if full not in self._changes and key not in self._read and await self._storage.read(key) is not None:
            raise ValueError(f"Topic {heading!r} exists. Read it with search_memory, then send the whole file.")
        _sized(content.strip())
        self._changes[full] = content.strip() if body.strip() else None
        return key


class BrainOverlayStore(FileMemoryStore):
    """Read-only view of the entire brain with pending dream changes overlaid in a single scan."""

    def __init__(self, storage: Storage, changes: dict[str, str | None], proposals: list[Proposal]) -> None:
        super().__init__(name="brain", description=BRAIN_DESCRIPTION, storage=storage, writable=False)
        self._changes = changes
        self._proposals = {proposal.name: proposal for proposal in proposals}

    async def search(self, query: str, options: SearchOptions | None = None) -> list[MemoryEntry]:
        entries: list[MemoryEntry] = []
        for entry in await super().search(query, options):
            rel = str((entry.metadata or {}).get("path", ""))
            if rel == LOG:
                continue
            full = f"memory/brain/{rel}"
            folder_name, sep, filename = rel.partition("/")
            if sep and (proposal := self._proposals.get(f"brain/{folder_name}")) is not None:
                proposal.mark_read(filename)
            text = self._changes.get(full, entry.content) if full in self._changes else entry.content
            if text is not None:
                entries.append(MemoryEntry(content=text, metadata=entry.metadata))
        return entries


def dream_model() -> Model:
    """The dream's model, from ``RON_DREAM_MODEL`` (``provider/model_id``) or ``panel_agent.default_selection()``."""
    from agent.api.core.panel_agent import PROVIDERS, build_model, default_selection

    raw = (getattr(config, "RON_DREAM_MODEL", "") or os.getenv("RON_DREAM_MODEL", "")).strip()
    if raw:
        provider, sep, model_id = raw.partition("/")
        if not sep or provider not in PROVIDERS or not model_id:
            raise ValueError(
                f"RON_DREAM_MODEL must be <provider>/<model id> with a provider in {PROVIDERS}, got {raw!r}"
            )
        return build_model(provider, model_id)  # type: ignore[arg-type]
    selected = default_selection()
    if selected is None:
        raise RuntimeError("No chat model provider is configured for dreaming.")
    return build_model(*selected)


async def _file(user_id: str, head: str, body: str, stores: list[Proposal], prompt: str = DREAM_PROMPT) -> None:
    """One dream call: a fresh agent files ``body`` into ``stores`` with the native memory tools, reading the
    whole brain, the transcripts and the user's saved context, and following the rule page and what the user's
    reviews taught it (``brain/dreaming``).

    Raises:
        RuntimeError: When it tried to write and no write succeeded, so the journal is kept.
    """
    brain = _brain(user_id)
    by_folder: dict[str, list[str]] = defaultdict(list)
    for key in await brain.list(""):
        if key.endswith(".md") and not _hidden(key) and "/" in key:
            by_folder[key.split("/", 1)[0]].append(key)
    listed: list[str] = []
    for store in stores:
        name = store.name.removeprefix("brain/")
        keys = sorted(by_folder.get(name, ()))
        sizes = [len(data or b"") for data in await asyncio.gather(*(brain.read(key) for key in keys))]
        listed.append(f"Pages in {store.name}: " + (", ".join(
            f"{key.removeprefix(f'{name}/').removesuffix('.md')} ({size:,} bytes)"
            for key, size in zip(keys, sizes, strict=True)) or "none yet"))
    storage = get_user_session_storage(user_id)
    lessons = [text.decode("utf-8", "replace") for text in await asyncio.gather(
        *(brain.read(key) for key in sorted(by_folder.get(DREAMING, ()))))
        if text]
    schema = await storage.read(f"memory/brain/{SCHEMA}")
    changes: dict[str, str | None] = stores[0]._changes if stores else {}
    readable: list[MemoryStore] = [
        BrainOverlayStore(storage, changes, stores),
        FileMemoryStore(name="transcripts", description="Every earlier conversation of the user's agents.",
                        storage=storage, writable=False),
        FileMemoryStore(name="context", description="What the user saved: pages, files and notes.",
                        storage=storage, writable=False)]
    dreamer = Agent(model=dream_model(), system_prompt=prompt, callback_handler=None,
                    plugins=[pacific_clock()],
                    memory_manager=MemoryManager(stores=[*stores, *readable], add_tool_config=True))
    rules = (schema.decode("utf-8", "replace") if schema is not None else SCHEMA_SEED) + "\n\n"
    taught = ("How this user wants their memory kept, from their reviews of earlier dreams:\n"
              + "\n\n".join(lessons) + "\n\n") if lessons else ""
    result = await dreamer.invoke_async(rules + taught + head + "\n".join(listed) + f"\n\n{body}")
    writes = result.metrics.tool_metrics.get("add_memory")
    if writes and not writes.success_count:
        raise RuntimeError("none of the dream's writes succeeded")


def _is_rate_limit_error(error: BaseException) -> bool:
    """True when an error or its cause indicates HTTP 429 / rate limiting."""
    status = getattr(error, "status_code", None) or getattr(getattr(error, "response", None), "status_code", None)
    if status == 429:
        return True
    cause = error.__cause__
    if cause is not None and cause is not error and _is_rate_limit_error(cause):
        return True
    name = type(error).__name__.lower()
    text = str(error).lower()
    return "ratelimit" in name or "429" in text or "rate limit" in text or "too many requests" in text


async def dream_versions(storage: Storage) -> list[tuple[str, DreamRecord]]:
    """Every dream's version and record, oldest first."""
    keys = sorted(
        key for key in await storage.list("memory/dreams/")
        if key.endswith(".json") and not key.endswith("/pending.json")
    )
    records = await asyncio.gather(*(storage.read(key) for key in keys))
    return [(key.rsplit("/", 1)[-1].removesuffix(".json"), json.loads(data)) for key, data in zip(keys, records, strict=True) if data]


async def pending_dream(user_id: str) -> tuple[str, DreamRecord] | None:
    """The dream that waits for the user's review, if any (O(1) via ``pending.json``, with negative caching)."""
    storage = get_user_session_storage(user_id)
    pointer = await storage.read(PENDING_POINTER)
    if pointer:
        try:
            payload = json.loads(pointer)
            if isinstance(payload, dict) and "version" in payload:
                version = payload.get("version")
                if version is None or version == "":
                    return None
                if isinstance(version, str):
                    raw = await storage.read(f"memory/dreams/{version}.json")
                    if raw:
                        record: DreamRecord = json.loads(raw)
                        if record.get("status") == "pending":
                            return (version, record)
        except (ValueError, TypeError):
            logger.debug("Invalid pending dream pointer for %s; falling back to scan", user_id)
    keys = sorted(
        (key for key in await storage.list("memory/dreams/")
         if key.endswith(".json") and not key.endswith("/pending.json")),
        reverse=True,
    )
    for key in keys:
        raw = await storage.read(key)
        if not raw:
            continue
        record = json.loads(raw)
        if record.get("status") == "pending":
            found_version = key.rsplit("/", 1)[-1].removesuffix(".json")
            await _write_pending_pointer(storage, found_version)
            return (found_version, record)
    await _write_pending_pointer(storage, None)
    return None


async def dream(user_id: str, *, manual: bool = False) -> str | None:
    """File every agent's journal into one pending version. Returns it, or ``None`` if nothing would change or an
    earlier dream still waits for review.

    A journal is filed in batches of :data:`DREAM_BATCH_CHARS`, and a batch's entries move to the transcripts once
    it is filed. An agent whose filing fails keeps the rest of its journal for the next dream; the others are still
    filed. The first version that changes anything also carries the rule page. Once the user approves a version,
    :func:`checkup` checks the whole wiki in a version of its own.
    """
    if manual:
        await _reset_pending_marker_if_present(user_id)
    async with _locks[user_id]:
        storage = get_user_session_storage(user_id)
        if await pending_dream(user_id) is not None:
            return None
        changes: dict[str, str | None] = {}
        common = {name: Proposal(user_id, name, changes) for name in (SHARED, PEOPLE, SOURCES, WIKI)}
        pending = sorted(key for key in await storage.list("memory/journal/") if key.endswith(".md"))
        # Every folder an agent has written or journaled into, so a review can correct a topic not yet in the brain.
        folders = sorted({key.split("/")[2] for prefix in ("memory/brain/", "memory/transcripts/")
                          for key in await storage.list(prefix) if key.endswith(".md")} - {DREAMING, *common})
        for agent, group in groupby(pending, key=lambda key: key.split("/")[2]):
            own = common.get(agent) or Proposal(user_id, agent, changes)
            stores = [own, *(store for store in common.values() if store is not own)]
            if agent == DREAMING:  # a review can correct any agent's topics
                stores += [Proposal(user_id, name, changes) for name in folders]
            keys = list(group)
            batch: dict[str, str] = {}
            try:
                for index, key in enumerate(keys):
                    text = (await storage.read(key) or b"").decode("utf-8", "replace")
                    batch[key] = f"[{key.rsplit('/', 1)[-1].removesuffix('.md')}]\n{text[:DREAM_BATCH_CHARS]}"
                    following = keys[index + 1:index + 2]
                    if not following or sum(map(len, batch.values())) >= DREAM_BATCH_CHARS:
                        await _file(user_id, f"Agent: {agent}\nIts own store: {own.name}\n",
                                    "Journal:\n" + "\n\n".join(batch.values()), stores)
                        for filed in batch:
                            await storage.write(filed.replace("memory/journal/", "memory/transcripts/", 1),
                                                await storage.read(filed) or b"")
                            await storage.delete(filed)
                        batch = {}
            except Exception as error:  # noqa: BLE001 - one agent's failure must not cost the others their dream
                if _is_rate_limit_error(error):
                    logger.warning("dream paused on rate limit (429) for agent %s: %s", agent, error)
                    raise
                logger.warning("dream failed for agent %s: %s", agent, error)
        if not any(key.endswith(".md") for key in await storage.list("memory/journal/")):
            await get_panel_storage().delete(_pending_key(user_id))
        if changes and f"memory/brain/{SCHEMA}" not in changes and await storage.read(f"memory/brain/{SCHEMA}") is None:
            changes[f"memory/brain/{SCHEMA}"] = SCHEMA_SEED
        return await _propose(storage, changes)


async def checkup(user_id: str) -> str | None:
    """Check the whole wiki once the user approved what a dream filed, as a version of its own for review. Returns
    it, or ``None`` if nothing would change or a dream still waits for review."""
    async with _locks[user_id]:
        storage = get_user_session_storage(user_id)
        if await pending_dream(user_id) is not None:
            return None
        changes: dict[str, str | None] = {}
        folders = sorted({key.split("/")[2] for prefix in ("memory/brain/", "memory/transcripts/")
                          for key in await storage.list(prefix) if key.endswith(".md")} - {DREAMING, SHARED, PEOPLE, SOURCES, WIKI})
        stores = [Proposal(user_id, name, changes) for name in (SHARED, PEOPLE, SOURCES, WIKI, *folders)]
        sizes: list[int] = []
        for prefix in ("memory/brain/", "memory/transcripts/", "memory/context/"):
            keys = [key for key in await storage.list(prefix) if key.endswith(".md") and not _hidden(key)]
            sizes.append(sum(len(data or b"") for data in await asyncio.gather(*(storage.read(key) for key in keys))))
        try:
            await _file(user_id, f"Wiki: {sizes[0]:,} bytes. Its sources: {sizes[1]:,} bytes of transcripts and "
                        + f"{sizes[2]:,} bytes of saved context.\n", "Check the wiki now.", stores, CHECKUP_PROMPT)
        except Exception as error:  # noqa: BLE001 - a failed checkup leaves the approved wiki as it is
            logger.warning("checkup failed: %s", error)
        return await _propose(storage, changes, checkup=True)


async def _propose(storage: Storage, changes: dict[str, str | None], *, checkup: bool = False) -> str | None:
    """Write ``changes`` that differ from the live pages as a pending version for the user's review."""
    befores = await asyncio.gather(*(storage.read(key) for key in changes))
    topics: dict[str, TopicChange] = {}
    for (key, after), data in zip(changes.items(), befores, strict=True):
        before = None if data is None else data.decode("utf-8", "replace")
        if after != before:
            topics[key] = TopicChange(before=before, after=after)
    if not topics:
        return None
    version = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    record = DreamRecord(status="pending", topics=topics, applied=[])
    if checkup:
        record["checkup"] = True
    await storage.write(f"memory/dreams/{version}.json", json.dumps(record).encode("utf-8"))
    await _write_pending_pointer(storage, version)
    return version


async def _set(user_id: str, key: str, text: str | None) -> None:
    """Change one topic a dream proposed (a ``memory/brain/`` key), keeping how it read before."""
    await write_page(_brain(user_id), key.removeprefix("memory/brain/"), None if text is None else text.encode("utf-8"))


async def apply_dream(user_id: str, version: str, review: list[tuple[str, bool, str]]) -> list[str]:
    """The user's review of a pending dream, as ``(topic key, right, comment)``: every topic marked right reaches the
    brain if it still reads as it did when the dream ran (Managed Agents' ``content_sha256`` precondition); the
    others stay as they are and go to the dreaming agent with their comments. An empty review dismisses the dream.
    Returns the topics applied."""
    async with _locks[user_id]:
        storage = get_user_session_storage(user_id)
        path = f"memory/dreams/{version}.json"
        data = await storage.read(path)
        if data is None:
            return []
        record: DreamRecord = json.loads(data)
        if record["status"] != "pending":
            return []
        right = {key for key, marked, _ in review if marked}
        for key, change in record["topics"].items():
            live = await storage.read(key)
            if key in right and (None if live is None else live.decode("utf-8", "replace")) == change["before"]:
                await _set(user_id, key, change["after"])
                record["applied"].append(key)
        record["status"] = "applied" if review else "dismissed"
        await storage.write(path, json.dumps(record).encode("utf-8"))
        await _delete_pending_pointer(storage)
        if record["applied"]:
            await log_change(_brain(user_id), *(
                f"{record['topics'][key].get('op') or ('lint' if key.endswith(f'/{WIKI}/checkup.md') else 'ingest')}"
                f" | {key.removeprefix('memory/brain/')}"
                for key in record["applied"]))
    if record["applied"] and not record.get("checkup") and not record.get("agents"):
        _background(checkup(user_id))
    wrong = [(key, comment) for key, marked, comment in review if not marked and key in record["topics"]]
    if wrong:
        items = "\n".join(f"- {key}: wrong" + (f". {comment.strip()}" if comment.strip() else "") for key, comment in wrong)
        items += "".join(f"\n- {key}: right" for key in record["applied"])
        await Journal(user_id, DREAMING).add(FEEDBACK_PROMPT.format(version=version, items=items))
    return record["applied"]


async def undo_dream(user_id: str, version: str | None = None) -> str | None:
    """Put back every topic an applied dream changed (the newest when ``version`` is ``None``) that still reads as
    the dream wrote it. Returns the version, or ``None`` if there is none."""
    async with _locks[user_id]:
        storage = get_user_session_storage(user_id)
        applied = [(name, record) for name, record in await dream_versions(storage)
                   if record["status"] == "applied" and (version is None or name == version)]
        if not applied:
            return None
        name, record = applied[-1]
        for key in record["applied"]:
            live = await storage.read(key)
            change = record["topics"][key]
            if (None if live is None else live.decode("utf-8", "replace")) == change["after"]:
                await _set(user_id, key, change["before"])
        record["status"] = "undone"
        await storage.write(f"memory/dreams/{name}.json", json.dumps(record).encode("utf-8"))
        if record["applied"]:
            await log_change(_brain(user_id), *(f"undo | {key.removeprefix('memory/brain/')}" for key in record["applied"]))
        return name


def _pending_key(user_id: str) -> str:
    return f"{PENDING}/{hashlib.sha256(user_id.encode('utf-8')).hexdigest()}"


def _encode_pending_payload(
    user_id: str,
    *,
    attempts: int = 0,
    next_attempt_at: float | None = None,
    last_error: str = "",
    dead_letter: bool = False,
) -> bytes:
    return json.dumps({
        "user_id": user_id,
        "attempts": attempts,
        "next_attempt_at": next_attempt_at,
        "last_error": last_error,
        "dead_letter": dead_letter,
    }).encode("utf-8")


def _parse_pending_payload(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8", "replace")
    try:
        parsed = json.loads(text)
    except ValueError:
        return {"user_id": text, "attempts": 0, "next_attempt_at": None, "last_error": "", "dead_letter": False}
    if isinstance(parsed, dict) and isinstance(parsed.get("user_id"), str) and parsed["user_id"]:
        next_at = parsed.get("next_attempt_at")
        return {
            "user_id": parsed["user_id"],
            "attempts": int(parsed.get("attempts") or 0),
            "next_attempt_at": float(next_at) if isinstance(next_at, (int, float)) else None,
            "last_error": str(parsed.get("last_error") or ""),
            "dead_letter": bool(parsed.get("dead_letter", False)),
        }
    return {"user_id": text, "attempts": 0, "next_attempt_at": None, "last_error": "", "dead_letter": False}


async def _reset_pending_marker_if_present(user_id: str) -> None:
    panel = get_panel_storage()
    key = _pending_key(user_id)
    if await panel.read(key) is not None:
        await panel.write(key, _encode_pending_payload(user_id))


def _mark_pending(user_id: str) -> None:
    """Mark the user for a dream, at most once per idle period from this process."""
    now, last = time.monotonic(), _marked.get(user_id)
    if last is not None and now - last < config.RON_MEMORY_IDLE_SECONDS:
        return
    _marked[user_id] = now
    _background(get_panel_storage().write(_pending_key(user_id), _encode_pending_payload(user_id)))


async def dream_due() -> None:
    """Dream for every marked user who has journaled nothing for ``RON_MEMORY_IDLE_SECONDS``."""
    panel = get_panel_storage()
    for key in await panel.list(f"{PENDING}/"):
        raw = await panel.read(key)
        if raw is None:
            continue
        marker = _parse_pending_payload(raw)
        if marker["dead_letter"]:
            continue
        now_ts = time.time()
        if marker["next_attempt_at"] is not None and marker["next_attempt_at"] > now_ts:
            continue
        user_id = marker["user_id"]
        journal = [name.rsplit("/", 1)[-1] for name in await get_user_session_storage(user_id).list("memory/journal/")
                   if name.endswith(".md")]
        if not journal:
            await panel.delete(key)
            continue
        newest = datetime.strptime(max(journal).split("-", 1)[0], "%Y%m%dT%H%M%S%f").replace(tzinfo=UTC)
        if (datetime.now(UTC) - newest).total_seconds() >= config.RON_MEMORY_IDLE_SECONDS:
            try:
                await dream(user_id)
            except Exception as error:  # noqa: BLE001 - stop sweep on 429; isolate other errors
                attempts = marker["attempts"] + 1
                dead_letter = attempts >= MAX_DREAM_RETRIES
                next_attempt_at: float | None = None
                if not dead_letter:
                    backoff = min(config.RON_MEMORY_IDLE_SECONDS * (2 ** (attempts - 1)), 86400.0)
                    next_attempt_at = now_ts + backoff
                await panel.write(
                    key,
                    _encode_pending_payload(
                        user_id,
                        attempts=attempts,
                        next_attempt_at=next_attempt_at,
                        last_error=str(error)[:500],
                        dead_letter=dead_letter,
                    ),
                )
                if _is_rate_limit_error(error):
                    logger.warning("dream sweep stopped on rate limit (429) at user %s: %s", user_id, error)
                    return
                logger.warning("dream failed for user %s (attempt %d/%d): %s", user_id, attempts, MAX_DREAM_RETRIES, error)
            else:
                if marker["attempts"] > 0 and await panel.read(key) is not None:
                    await panel.write(key, _encode_pending_payload(user_id))


async def run_dreams() -> None:
    """Oubli's API is the one dreamer: every ``RON_MEMORY_IDLE_SECONDS`` it dreams for each user who is due, whichever
    process journaled, signed in or not."""
    while True:
        try:
            await dream_due()
        except Exception as error:  # noqa: BLE001 - a storage hiccup must not end the dreams
            logger.warning("dreams could not run: %s", error)
        await asyncio.sleep(config.RON_MEMORY_IDLE_SECONDS)
