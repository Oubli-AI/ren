"""Offline unit tests for the Pacific clock ContextInjector and BidiAgent restart hook."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from strands.bidi.hooks import BidiBeforeConnectionRestartEvent
from strands.hooks import HookRegistry
from strands.vended_plugins.context_injector import ContextInjector

from agent.api.core.clock import (
    PACIFIC_CLOCK_NAME,
    BidiPacificClockHook,
    ensure_pacific_clock,
    format_pacific_clock_block,
    pacific_clock,
    with_pacific_clock,
)


def test_format_pacific_clock_block_uses_america_los_angeles() -> None:
    # 2026-07-04 19:30:00 UTC -> 2026-07-04 12:30:00 PDT (UTC-07:00)
    summer = format_pacific_clock_block(datetime(2026, 7, 4, 19, 30, 0, tzinfo=UTC))
    assert "## Current Date & Time (Pacific)" in summer
    assert "Saturday, 2026-07-04 12:30:00 PDT" in summer
    assert "12:30 PM America/Los_Angeles, UTC-07:00" in summer

    # 2026-01-15 19:30:00 UTC -> 2026-01-15 11:30:00 PST (UTC-08:00)
    winter = format_pacific_clock_block(datetime(2026, 1, 15, 19, 30, 0, tzinfo=UTC))
    assert "Thursday, 2026-01-15 11:30:00 PST" in winter
    assert "11:30 AM America/Los_Angeles, UTC-08:00" in winter


def test_ensure_pacific_clock_adds_once_and_dedupes() -> None:
    other = ContextInjector(lambda _ctx: "other", name="other:injector", trigger="userTurn")
    first = ensure_pacific_clock([other])
    assert len(first) == 2
    assert getattr(first[0], "name", None) == PACIFIC_CLOCK_NAME
    assert first[1] is other

    # Calling again with duplicates preserves a single clock injector
    dup = ensure_pacific_clock([pacific_clock(), other, pacific_clock()])
    clocks = [p for p in dup if getattr(p, "name", None) == PACIFIC_CLOCK_NAME]
    assert len(clocks) == 1
    assert len(dup) == 2


def test_with_pacific_clock_stamps_and_replaces_without_duplicating() -> None:
    t1 = datetime(2026, 7, 4, 19, 0, 0, tzinfo=UTC)
    t2 = datetime(2026, 7, 4, 20, 15, 0, tzinfo=UTC)
    stamped = with_pacific_clock("You are Oubli.", now=t1)
    assert stamped.startswith("You are Oubli.\n\n## Current Date & Time (Pacific)\n")
    assert "12:00:00 PDT" in stamped

    refreshed = with_pacific_clock(stamped, now=t2)
    assert refreshed.count("## Current Date & Time (Pacific)") == 1
    assert "13:15:00 PDT" in refreshed
    assert "12:00:00 PDT" not in refreshed


def test_bidi_pacific_clock_hook_refreshes_on_connection_restart() -> None:
    fake_agent = SimpleNamespace(system_prompt="You are Oubli.\n\n## Current Date & Time (Pacific)\nCurrent date and time: old")
    registry = HookRegistry()
    BidiPacificClockHook().register_hooks(registry)
    callbacks = list(registry.get_callbacks_for(BidiBeforeConnectionRestartEvent(agent=fake_agent, reason="scheduled")))
    assert len(callbacks) == 1
    callbacks[0](BidiBeforeConnectionRestartEvent(agent=fake_agent, reason="scheduled"))
    assert fake_agent.system_prompt.count("## Current Date & Time (Pacific)") == 1
    assert "America/Los_Angeles" in fake_agent.system_prompt
    assert "old" not in fake_agent.system_prompt
