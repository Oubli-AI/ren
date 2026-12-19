"""Why the last agent instance stopped, told to the fresh instance that takes over (Tim, 2026-12-12).

Strands has no way to hand a failure reason to a new instance, so the words are ours. They reach the model through
``EphemeralContextPlugin`` (``InvokeModelStage.Input`` middleware): appended to the outgoing request copy only,
never mutating ``agent.messages`` or session snapshots. A voice agent takes no plugins (``BidiAgent``), so it gets
``describe`` in its system prompt instead.
"""

from __future__ import annotations

from typing import Any

from strands import Agent
from strands.hooks import AfterModelCallEvent
from strands.plugins import hook

from agent.api.core.retry_policy import EphemeralContextPlugin

#: The plugin's name.
FAILURE_NOTE_INJECTOR = "ron:failure-note"


def describe(error: object) -> str:
    """The note: that a new agent took over, and the error the last one stopped on."""
    reason = f"{type(error).__name__}: {error}" if isinstance(error, BaseException) else str(error)
    return ("The previous agent working on this conversation stopped, and you are a new agent continuing it. "
            f"Why it stopped: {reason}")


class FailureNote(EphemeralContextPlugin):
    """One per conversation, shared by every instance it builds: ``arm`` it when a fresh instance takes over."""

    name: str = FAILURE_NOTE_INJECTOR

    def __init__(self) -> None:
        super().__init__(self._take_note, name=FAILURE_NOTE_INJECTOR)
        #: The last model error any instance hit, for a caller that only learns that the run failed.
        self.last_error: Exception | None = None
        self._note: str | None = None

    @hook
    def _model_failed(self, event: AfterModelCallEvent) -> None:
        if event.exception is not None:
            self.last_error = event.exception

    def arm(self, error: object, agent: Agent | None = None) -> None:
        """Tell the next model call why the last instance stopped (never mutates ``agent.messages``)."""
        del agent
        self._note, self.last_error = describe(error), None

    def _take_note(self, context: Any) -> str | None:
        messages = getattr(context, "messages", None)
        if messages and messages[-1].get("role") != "user":
            return None
        note, self._note = self._note, None
        return note
