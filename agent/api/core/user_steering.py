"""A person's message to one running agent of a tree, delivered as Strands' documented ``Guide``.

Interventions (``strands.interventions``): on ``before_model_call`` a ``Guide`` "injects feedback as user message", so
the agent reads the message at its next model call, after any tool in progress. The vended ``subagent``, ``graph``
and ``swarm`` tools' default builder gives every child "the parent's intervention handler instances"
(``strands.multiagent.spec._default_builder``), and the harness rebuilds its ``subagent`` child from the parent's
``create_harness`` arguments, ``interventions`` included (``strands_harness.tools.subagent``). One handler on the root
therefore sees every agent of the tree, and a message waits here until the agent it names calls its model.

A message names its agent the way the stream shows it: ``""`` for the root, ``subagent`` for the ``subagent`` tool's
child and the node id for a graph or swarm node (a node's agent takes its spec's name). Two running agents with one
name share its messages: the first to call its model reads them.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from strands import Agent
from strands.agent.agent import _DEFAULT_AGENT_NAME
from strands.hooks import BeforeModelCallEvent
from strands.interventions import Guide, InterventionHandler, Proceed

ROOT = ""
SUBAGENT = "subagent"
FIXER_NAME = "Oubli Tool Fixer"
"""The per-user tool fixer (``tool_repair.build_fixer``), by its agent name: messages to it are addressed to this."""


@dataclass(frozen=True)
class Steer:
    """One message for the agent named ``target``."""

    id: str
    target: str
    message: str


class UserSteering(InterventionHandler):
    """Hold each message until its agent's next model call, then hand it over as ``Guide``.

    ``on_delivered`` is called with the messages an agent read, on the thread that agent runs on.
    """

    def __init__(self, on_delivered: Callable[[str, list[Steer]], None] | None = None) -> None:
        self.root: Agent | None = None
        self._on_delivered = on_delivered
        self._queue: list[Steer] = []
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return "user"

    def send(self, steer: Steer) -> None:
        with self._lock:
            self._queue.append(steer)

    def take(self, target: str | None = None) -> list[Steer]:
        """Withdraw the messages not yet read: one agent's, or every agent's."""
        with self._lock:
            taken = [steer for steer in self._queue if target is None or steer.target == target]
            self._queue = [steer for steer in self._queue if steer not in taken]
        return taken

    def target_of(self, agent: Agent) -> str:
        if agent is self.root:
            return ROOT
        # The harness's subagent child is built from the parent's create_harness arguments, which carry no name, so it
        # has Agent's default name; a builder that names the child after the tool's spec names it ``subagent``.
        if agent.name == _DEFAULT_AGENT_NAME:
            return SUBAGENT
        return agent.name

    def before_model_call(self, event: BeforeModelCallEvent, **kwargs: Any) -> Proceed | Guide:
        target = self.target_of(event.agent)
        steers = self.take(target)
        if not steers:
            return Proceed()
        if self._on_delivered is not None:
            self._on_delivered(target, steers)
        return Guide(feedback="\n\n".join(steer.message for steer in steers))


def node_changes(event: Mapping[str, object]) -> list[tuple[str, str]]:
    """The ``multiagent_node_start`` and ``multiagent_node_stop`` events in a kept event, however deep its tool
    streams nest them, as (type, node id)."""
    kind, node_id = event.get("type"), event.get("node_id")
    if kind in ("multiagent_node_start", "multiagent_node_stop") and isinstance(node_id, str):
        return [(str(kind), node_id)]
    inner = event.get("event")
    tool_stream = event.get("tool_stream_event")
    if isinstance(tool_stream, Mapping):
        inner = tool_stream.get("data")
    return node_changes(inner) if isinstance(inner, Mapping) else []
