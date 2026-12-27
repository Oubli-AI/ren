"""Why the last agent instance stopped, told to the fresh instance that takes over (Tim, 2026-12-12).

Strands has no way to hand a failure reason to a new instance, so the words are ours. They reach the model through
Strands' own ``ContextInjector`` (https://strandsagents.com/docs/user-guide/concepts/plugins/context-injector/):
an ``injected`` block in the latest user message, on the fresh instance's next model call, which the chat never
shows. A voice agent takes no plugins (``BidiAgent``), so it gets ``describe`` in its system prompt instead.
"""

from __future__ import annotations

from strands import Agent
from strands.hooks import AfterModelCallEvent
from strands.plugins import hook
from strands.vended_plugins.context_injector import ContextInjector, InjectionContext

#: The injector's name, stored with every block it writes.
FAILURE_NOTE_INJECTOR = "ron:failure-note"


def describe(error: object) -> str:
    """The note: that a new agent took over, and the error the last one stopped on."""
    reason = f"{type(error).__name__}: {error}" if isinstance(error, BaseException) else str(error)
    return ("The previous agent working on this conversation stopped, and you are a new agent continuing it. "
            f"Why it stopped: {reason}")


class FailureNote(ContextInjector):
    """One per conversation, shared by every instance it builds: ``arm`` it when a fresh instance takes over."""

    def __init__(self) -> None:
        super().__init__(self._take_note, name=FAILURE_NOTE_INJECTOR, trigger="everyTurn")
        #: The last model error any instance hit, for a caller that only learns that the run failed.
        self.last_error: Exception | None = None
        self._note: str | None = None

    @hook
    def _model_failed(self, event: AfterModelCallEvent) -> None:
        # None once a call succeeds, so an older error is never taken for what stopped the run.
        self.last_error = event.exception

    def arm(self, error: object, agent: Agent | None = None) -> None:
        """Tell ``agent``'s next model call why the last instance stopped.

        The injector writes once per user message, so when the restored conversation's latest message still holds an
        earlier note (a second failure at the same point), that note is taken out and the new one written instead.
        """
        self._note, self.last_error = describe(error), None
        if agent is None or not agent.messages or agent.messages[-1]["role"] != "user":
            return
        latest = agent.messages[-1]
        content = [block for block in latest["content"]
                   if not ("injected" in block and block["injected"]["source"] == FAILURE_NOTE_INJECTOR)]
        if len(content) != len(latest["content"]):
            agent.messages[-1] = {**latest, "content": content}

    def _take_note(self, _context: InjectionContext) -> str | None:
        note, self._note = self._note, None
        return note
