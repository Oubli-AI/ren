"""Teach Ron's own copy of the daily journal tool, bound to one lesson workspace.

This is a copy of ``agent/tools/strands_tools/devops/journal.py`` with the same four
actions (``write``/``read``/``list``/``add_task``), the same Markdown layout
(``## HH:MM:SS`` entries, ``## HH:MM:SS - Task`` + ``- [ ] task``) and the same
result shapes. It differs only where the original cannot run inside a native
``BidiAgent`` lesson:

- the journal directory is a factory argument (the lesson workspace), not
  ``cwd()``/``RON_AGENT_SANDBOX_ROOT`` — no global environment or ``chdir``;
- ``date`` is validated as ``YYYY-MM-DD`` so it can never escape the directory;
- the tool is ``async`` with file IO in ``asyncio.to_thread`` (the Bidi tool
  executor awaits tool streams) and prints no rich console panels;
- every ``write``/``add_task`` is also forwarded to ``on_entry`` so the
  ``TeachingService`` journal remains the single evidence source for the review
  digest and approval; the Markdown file is the agent-facing mirror.

Also provides ``copy_into_lesson``, which copies an existing file into the workspace without ever
modifying the source.
"""

from __future__ import annotations

import asyncio
import re
import shutil
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from strands import tool

OnEntry = Callable[[str, str], Awaitable[Any]]
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_COPY_BYTES = 5 * 1024 * 1024


def lesson_workspace(root: Path, scope: str, session_id: str) -> Path:
    """The lesson's private directory under the teaching storage root."""
    return root / scope / "workspaces" / session_id


def _validated_date(date_str: str | None) -> str:
    if date_str is None:
        return datetime.now().strftime("%Y-%m-%d")
    if not _DATE.fullmatch(date_str):
        raise ValueError("date must be YYYY-MM-DD")
    datetime.strptime(date_str, "%Y-%m-%d")
    return date_str


def _inside(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def create_lesson_journal(journal_root: Path, on_entry: OnEntry | None = None) -> Any:
    """Build the lesson-bound ``journal`` tool.

    Args:
        journal_root: Directory that receives ``journal/<date>.md`` files.
        on_entry: Awaited with ``(kind, text)`` after each ``write`` (``observation``) and
            ``add_task`` (``task``) so the durable service journal records the same evidence.
    """
    journal_root = Path(journal_root)

    def ensure_journal_dir() -> Path:
        journal_dir = journal_root / "journal"
        journal_dir.mkdir(parents=True, exist_ok=True)
        return journal_dir

    def get_journal_path(date_str: str | None = None) -> Path:
        return ensure_journal_dir() / f"{_validated_date(date_str)}.md"

    def append(path: Path, text: str) -> None:
        with open(path, "a") as handle:
            handle.write(text)

    @tool
    async def journal(action: str, content: str | None = None, date: str | None = None,
                      task: str | None = None) -> dict[str, Any]:
        """Create and manage this lesson's daily journal entries with tasks and notes.

        Record every observable interaction here as it happens: what the user said, what
        you said, what you saw on the shared screen, and open questions. Entries are
        stored as Markdown in the lesson workspace, organized by date, and mirrored into
        the durable lesson evidence that the user later reviews and approves.

        Args:
            action: Action to perform (write/read/list/add_task)
            content: Content to write (required for write action)
            date: Date in YYYY-MM-DD format (defaults to today)
            task: Task to add (required for add_task action)

        Returns:
            Dictionary containing status and response content:
            Success case: Returns confirmation of the action performed
            Error case: Returns information about what went wrong
        """
        try:
            if action == "write":
                if not content:
                    return {"status": "error", "content": [{"text": "Content is required for write action"}]}
                journal_path = get_journal_path(date)
                timestamp = datetime.now().strftime("%H:%M:%S")
                await asyncio.to_thread(append, journal_path, f"\n## {timestamp}\n{content}\n")
                if on_entry is not None:
                    await on_entry("observation", content)
                return {"status": "success", "content": [{"text": f"Added entry to journal: {journal_path}"}]}

            elif action == "read":
                journal_path = get_journal_path(date)
                if not journal_path.exists():
                    return {"status": "error", "content": [{"text": f"No journal found for date: {journal_path.stem}"}]}
                text = await asyncio.to_thread(journal_path.read_text)
                return {"status": "success", "content": [{"text": text}]}

            elif action == "list":
                journal_dir = ensure_journal_dir()
                journals = sorted(journal_dir.glob("*.md"))
                if not journals:
                    return {"status": "success", "content": [{"text": "No journal entries found"}]}
                entries = []
                for journal_file in journals:
                    text = await asyncio.to_thread(journal_file.read_text)
                    entries.append({
                        "date": journal_file.stem,
                        "entry_count": len([line for line in text.split("\n") if line.startswith("## ")]),
                        "task_count": text.count("- [ ]"),
                    })
                return {"status": "success", "content": [{"text": f"Listed {len(entries)} journal entries"},
                                                          {"json": {"entries": entries}}]}

            elif action == "add_task":
                if not task:
                    return {"status": "error", "content": [{"text": "Task is required for add_task action"}]}
                journal_path = get_journal_path(date)
                timestamp = datetime.now().strftime("%H:%M:%S")
                await asyncio.to_thread(append, journal_path, f"\n## {timestamp} - Task\n- [ ] {task}\n")
                if on_entry is not None:
                    await on_entry("task", task)
                return {"status": "success", "content": [{"text": f"Added task to journal: {journal_path}"}]}

            return {"status": "error", "content": [{"text": f"Unknown action: {action}"}]}
        except Exception as error:
            return {"status": "error", "content": [{"text": f"Error: {str(error)}"}]}

    return journal


_DENIED_PARTS: frozenset[str] = frozenset({".env", ".git"})


def _has_denied_part(path: Path) -> bool:
    return any(part in _DENIED_PARTS or part.startswith(".env.") for part in path.parts)


def create_copy_tool(workspace: Path, on_entry: OnEntry | None = None, *, allowed_roots: Sequence[Path]) -> Any:
    """``copy_into_lesson``: copy an existing file from ``allowed_roots`` into the lesson workspace."""
    workspace = Path(workspace)
    resolved_roots = tuple(Path(root).expanduser().resolve() for root in allowed_roots)
    if not resolved_roots:
        raise ValueError("allowed_roots must not be empty")

    def copy(source: Path, destination: Path) -> int:
        workspace.mkdir(parents=True, exist_ok=True)
        if not source.is_file():
            raise FileNotFoundError(f"{source} is not a file")
        if source.stat().st_size > MAX_COPY_BYTES:
            raise ValueError(f"{source} exceeds {MAX_COPY_BYTES} bytes")
        if destination.exists():
            raise FileExistsError(f"{destination} already exists in the lesson workspace")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        return destination.stat().st_size

    @tool
    async def copy_into_lesson(source_path: str, destination: str) -> dict[str, Any]:
        """Copy an existing tool or skill file into this lesson's workspace to build on it.

        Existing tools and skills are never modified; make a copy here and edit the copy.
        The destination is relative to the lesson workspace and must not already exist.

        Args:
            source_path: Absolute path of the existing file to copy.
            destination: Relative path inside the lesson workspace for the copy.
        """
        raw_source = Path(source_path).expanduser()
        if _has_denied_part(raw_source) or _has_denied_part(Path(destination)):
            raise ValueError("copying .env or .git paths is not allowed")
        source = raw_source.resolve(strict=True)
        if _has_denied_part(source):
            raise ValueError("copying .env or .git paths is not allowed")
        if not any(_inside(root, source) for root in resolved_roots):
            raise ValueError("source must reside inside an allowed tools or skills root")
        workspace_resolved = workspace.resolve()
        if _inside(workspace_resolved, source):
            raise ValueError("source must be an existing file outside the lesson workspace")
        if Path(destination).is_absolute():
            raise ValueError("destination must stay inside the lesson workspace")
        target = (workspace / destination).resolve()
        if not _inside(workspace_resolved, target):
            raise ValueError("destination must stay inside the lesson workspace")
        size = await asyncio.to_thread(copy, source, target)
        if on_entry is not None:
            await on_entry("copy", f"Copied {source} to lesson workspace as {destination} ({size} bytes)")
        return {"status": "success", "content": [{"text": f"Copied {size} bytes to {target}"}]}

    return copy_into_lesson
