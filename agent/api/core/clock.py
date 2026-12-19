"""Pacific date+time (`America/Los_Angeles`) via Strands' native `ContextInjector` and `BidiAgent` restart hook."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime
from typing import Any, Final, override
from zoneinfo import ZoneInfo

from strands.bidi.hooks import BidiBeforeConnectionRestartEvent
from strands.hooks import HookProvider, HookRegistry
from strands.vended_plugins.context_injector import ContextInjector

PACIFIC_TZ: Final = ZoneInfo("America/Los_Angeles")
PACIFIC_CLOCK_NAME: Final = "ron:pacific-clock"
_CLOCK_RE: Final = re.compile(r"\n*## Current Date & Time \(Pacific\)\nCurrent date and time: [^\n]+")


def format_pacific_clock_block(now: datetime | None = None) -> str:
    """Format the current Pacific date and time block (`America/Los_Angeles`)."""
    current = now.astimezone(PACIFIC_TZ) if now is not None else datetime.now(PACIFIC_TZ)
    offset = current.strftime("%z")
    utc_offset = f"{offset[:3]}:{offset[3:]}" if len(offset) == 5 else offset
    tz_label = current.tzname() or "PT"
    clock_12h = current.strftime("%I:%M %p").lstrip("0")
    return (
        "## Current Date & Time (Pacific)\n"
        f"Current date and time: {current.strftime('%A, %Y-%m-%d %H:%M:%S')} {tz_label} "
        f"({clock_12h} America/Los_Angeles, UTC{utc_offset})"
    )


def pacific_clock() -> ContextInjector:
    """Strands native `ContextInjector(trigger='userTurn')` supplying the live Pacific clock."""
    return ContextInjector(lambda _context: format_pacific_clock_block(), name=PACIFIC_CLOCK_NAME, trigger="userTurn")


def ensure_pacific_clock(plugins: Sequence[Any] | None = None) -> list[Any]:
    """Return `plugins` with exactly one `ron:pacific-clock` `ContextInjector` (deduped)."""
    items = list(plugins or ())
    existing = next((plugin for plugin in items if getattr(plugin, "name", None) == PACIFIC_CLOCK_NAME), None)
    rest = [plugin for plugin in items if getattr(plugin, "name", None) != PACIFIC_CLOCK_NAME]
    return [existing if existing is not None else pacific_clock(), *rest]


def with_pacific_clock(system_prompt: str | None, *, now: datetime | None = None) -> str:
    """Stamp or refresh the Pacific clock block on a `BidiAgent` system prompt."""
    cleaned = _CLOCK_RE.sub("", system_prompt or "").rstrip()
    block = format_pacific_clock_block(now)
    return f"{cleaned}\n\n{block}" if cleaned else block


class BidiPacificClockHook(HookProvider):
    """Refresh a `BidiAgent`'s stamped Pacific clock before every connection restart."""

    @override
    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BidiBeforeConnectionRestartEvent, self._on_restart)

    def _on_restart(self, event: BidiBeforeConnectionRestartEvent) -> None:
        prompt = event.agent.system_prompt
        if prompt is None or isinstance(prompt, str):
            event.agent.system_prompt = with_pacific_clock(prompt)
