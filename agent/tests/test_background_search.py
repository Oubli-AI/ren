"""The ``research_agent`` (Strands' ``subagent``) runs in the background on every agent: the agent keeps working,
the research agent's progress reaches the screen while it runs, and its answer reaches the agent at the agent's next model
call once it is done. Its ``agent_type`` is the search effort, fast to max.

Offline: a slow stand-in for the research agent, no paid model call.
"""

from __future__ import annotations

import asyncio
import copy
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from strands import Agent, tool
from strands.models.model import Model
from strands.multiagent import AgentSpec

from agent.api.core import web_tools
from agent.tests.test_panel_runtime import factory_for, manager_for

SEARCH_SECONDS = 1.5


class SlowSearcher(Model):
    """Stands in for the research agent's model: streams its answer in pieces over ``SEARCH_SECONDS``."""

    finished_at: float | None = None

    def get_config(self):
        return {"model_id": "slow-searcher"}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        yield {"messageStart": {"role": "assistant"}}
        for piece in ("The Verve+ ", "is the best ", "e-bike."):
            await asyncio.sleep(SEARCH_SECONDS / 3)
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": piece}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}
        SlowSearcher.finished_at = time.monotonic()


class Asker(Model):
    """The agent: searches, says it is on it while the search runs, then answers from what the search found."""

    def __init__(self):
        self.calls: list[tuple[float, list]] = []

    def get_config(self):
        return {"model_id": "asker"}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.calls.append((time.monotonic(), copy.deepcopy(messages)))
        yield {"messageStart": {"role": "assistant"}}
        if len(self.calls) == 1:
            yield {"contentBlockStart": {"contentBlockIndex": 0,
                                         "start": {"toolUse": {"toolUseId": "search-1", "name": "research_agent"}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(
                {"task": "Which e-bike is best?", "agent_type": "max"})}}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "tool_use"}}
            return
        text = "Searching; meanwhile here is what I know." if len(self.calls) == 2 else "Done."
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": text}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}


@pytest.fixture
def slow_searcher(monkeypatch: pytest.MonkeyPatch):
    SlowSearcher.finished_at = None
    used: list[str] = []

    class Effort(SlowSearcher):
        def __init__(self, level: str) -> None:
            self.level = level

        async def stream(self, *args, **kwargs):
            used.append(self.level)
            async for event in super().stream(*args, **kwargs):
                yield event

    web_tools.research_agent.cache_clear()
    monkeypatch.setattr(web_tools, "_child", lambda spec: Agent(model=Effort(spec.agent_type), callback_handler=None))
    yield used
    web_tools.research_agent.cache_clear()


def test_the_agent_keeps_working_while_the_research_agent_searches_and_gets_its_answer(slow_searcher: list[str]) -> None:
    async def scenario():
        model = Asker()
        policy = web_tools.search_in_background({"agentic": ["*"], "wait_for_completion": True})
        manager = manager_for(factory_for(model, tools=[web_tools.research_agent()], background_tasks=policy))
        session = await manager.start("u", "search", "Which e-bike is best?")
        seen: list[tuple[float, dict]] = []
        async for event in session.events(0, run_id=session.run_id):
            seen.append((time.monotonic(), event))
            if event["type"] == "run_finished":
                break
        await manager.shutdown()
        return model, seen

    model, seen = asyncio.run(scenario())
    assert SlowSearcher.finished_at is not None
    assert slow_searcher == ["max"], "the effort the agent asked for"
    # The agent went on to its next model call while it was still searching.
    assert model.calls[1][0] < SlowSearcher.finished_at
    receipt = json.dumps(model.calls[1][1][-1])
    assert "Background task dispatched." in receipt
    # Its progress reached the screen while it searched.
    progress = [at for at, event in seen if event["type"] == "background_event" and "tool_stream_event" in event["event"]]
    assert progress and min(progress) < SlowSearcher.finished_at
    assert "is the best" in json.dumps([event for _, event in seen if event["type"] == "background_event"])
    # The answer reached the agent at its next model call after the search was done.
    last_at, last_messages = model.calls[-1]
    assert last_at >= SlowSearcher.finished_at
    assert "The Verve+ is the best e-bike." in json.dumps(last_messages)
    assert seen[-1][1]["type"] == "run_finished"


def test_every_agents_policy_keeps_its_own_entries_and_adds_the_research_agent() -> None:
    assert web_tools.search_in_background(None) == {"always": ["research_agent"]}
    assert web_tools.search_in_background(True) == {"always": ["research_agent"]}
    assert web_tools.search_in_background(False) is False, "/background off turns it off"
    assert web_tools.search_in_background({"always": ["journal"], "agentic": ["*"]}) == {
        "always": ["journal", "research_agent"], "agentic": ["*"]}


def test_the_search_effort_is_strands_agent_type() -> None:
    web_tools.research_agent.cache_clear()
    spec = web_tools.research_agent().tool_spec
    assert spec["name"] == "research_agent"
    effort = spec["inputSchema"]["json"]["properties"]["agent_type"]
    assert effort["enum"] == ["fast", "low", "medium", "high", "xhigh", "max"]
    assert "Omit to use the default ('high')" in effort["description"]
    assert "instructions" not in spec["inputSchema"]["json"]["properties"]


class OneProgram(SlowSearcher):
    """Writes ``code`` as its first request, then answers."""

    def __init__(self, code: str) -> None:
        self.code = code
        self.requests: list[tuple[list, set[str], str]] = []

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.requests.append((copy.deepcopy(messages), {spec["name"] for spec in tool_specs or ()}, system_prompt))
        if len(self.requests) > 1:
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event
            return
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockStart": {"contentBlockIndex": 0,
                                     "start": {"toolUse": {"toolUseId": "code-1", "name": "programmatic_tool_caller"}}}}
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps({"code": self.code})}}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "tool_use"}}


def research(monkeypatch: pytest.MonkeyPatch, model: OneProgram, servers: list) -> str:
    """One research job on ``model`` with ``servers`` connected: what its program printed."""
    from agent.api.core import panel_agent, provider_clients

    monkeypatch.setattr(panel_agent, "build_model", lambda *args: model)
    monkeypatch.setattr(provider_clients, "connected_mcp_clients", lambda clients: servers)
    child = web_tools._child(AgentSpec(name="research_agent", agent_type="high", instructions="", tools=[]))
    assert "e-bike" in str(asyncio.run(child.invoke_async("Which e-bike is best?")))
    assert len(model.requests) == 2, "one request writes the program, one answers"
    return model.requests[1][0][-1]["content"][0]["toolResult"]["content"][0]["text"]


def test_research_does_twenty_look_ups_in_two_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    """The research agent has Strands' ``programmatic_tool_caller`` and is told to use it (Tim, 2026-12-25), so a whole job
    can be one request that writes the look-ups as a program and one that answers."""

    @tool
    async def crawl4ai_md(url: str) -> str:
        """Convert a web page into Markdown."""
        return f"The page at {url}"

    model = OneProgram("calls = [crawl4ai_md(url=f'https://example.com/{i}') for i in range(20)]\n"
                       "for call in calls:\n    print(await call)")
    printed = research(monkeypatch, model, [crawl4ai_md])
    assert printed.splitlines() == [f"The page at https://example.com/{i}" for i in range(20)]
    _, tools, prompt = model.requests[0]
    assert tools == {"crawl4ai_md", "http_request", "programmatic_tool_caller", "retrieve_context"}
    assert web_tools.ONE_STEP in prompt and web_tools.READ_WITH_CRAWL4AI in prompt


class ManyPages(OneProgram):
    """Reads ``pages`` pages one after another, then answers. It takes 1,000,000 tokens, as Mistral 5 Nano does."""

    def __init__(self, pages: int) -> None:
        super().__init__("")
        self.pages = pages
        self.sent: list[int] = []
        self.summaries = 0

    def get_config(self):
        return {"model_id": "many-pages", "context_window_limit": 1_000_000}

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.sent.append(await self.count_tokens(messages))
        usage = {"inputTokens": self.sent[-1], "outputTokens": 0, "totalTokens": self.sent[-1]}
        yield {"metadata": {"usage": usage, "metrics": {"latencyMs": 0}}}
        if "summarize" in messages[-1]["content"][-1].get("text", ""):
            self.summaries += 1
        elif self.pages:
            self.pages -= 1
            yield {"messageStart": {"role": "assistant"}}
            yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {
                "toolUseId": f"page-{self.pages}", "name": "crawl4ai_md"}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps({"url": str(self.pages)})}}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "tool_use"}}
            return
        async for event in super(OneProgram, self).stream(messages, tool_specs, system_prompt, **kwargs):
            yield event


@pytest.mark.parametrize(("pages", "tokens", "summarized"), [(2, 50_000, False), (12, 50_000, True), (1, 200_000, False)])
def test_long_research_never_outgrows_its_model(monkeypatch: pytest.MonkeyPatch, pages: int, tokens: int, summarized: bool) -> None:
    """Strands' context management (https://strandsagents.com/docs/user-guide/sdk/context-management/): pages are read
    whole, the conversation is summarized at 128,000 tokens, and one page longer than that leaves a preview."""
    from agent.api.core import panel_agent, provider_clients

    @tool
    async def crawl4ai_md(url: str) -> str:
        """Convert a web page into Markdown."""
        return f"Page {url} " + "word" * tokens

    monkeypatch.setattr(f"{__name__}.SEARCH_SECONDS", 0)
    model = ManyPages(pages)
    monkeypatch.setattr(panel_agent, "build_model", lambda *args: model)
    monkeypatch.setattr(provider_clients, "connected_mcp_clients", lambda clients: [crawl4ai_md])
    child = web_tools._child(AgentSpec(name="research_agent", agent_type="max", instructions="", tools=[]))
    assert "e-bike" in str(asyncio.run(child.invoke_async("Which e-bike is best?")))
    assert bool(model.summaries) is summarized and max(model.sent) < 128_000
    assert (max(model.sent) > tokens) is (tokens < 128_000), "a page is read whole unless it alone fills the conversation"


def test_research_tries_a_failed_connection_again(monkeypatch: pytest.MonkeyPatch) -> None:
    """Strands' ``ModelRetryStrategy``, as its docs extend it to other failures: one lost connection doesn't end the search."""
    class Drops(OneProgram):
        dropped = False

        async def stream(self, *args, **kwargs):
            if not self.dropped:
                self.dropped = True
                raise RuntimeError("Connection error.")
            async for event in super().stream(*args, **kwargs):
                yield event

    async def no_wait(_delay: float, _cancel_signal: object) -> None:
        return None

    monkeypatch.setattr("strands.event_loop._retry._wait_for_retry_delay", no_wait)
    model = Drops("print('found')")
    assert research(monkeypatch, model, []).strip() == "found" and model.dropped


@pytest.fixture
def website():
    """A website with a page, an address that moved to it, and a closed page."""
    class Pages(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response({"/page": 200, "/moved": 301}.get(self.path, 403))
            if self.path == "/moved":
                self.send_header("Location", "/page")
            self.end_headers()
            if self.path == "/page":
                self.wfile.write(b"<p>The Verve+</p>")

        def log_message(self, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Pages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_research_opens_web_pages_without_any_tool_server(monkeypatch: pytest.MonkeyPatch, website: str) -> None:
    """With no tool server connected the research agent still opens pages, with Strands' ``http_request`` (Tim, 2026-12-25:
    "There's literally an http_request tool"), is told of no tool it lacks, and one closed page doesn't lose the others."""
    model = OneProgram(f"""urls = ["{website}/closed", "{website}/page", "{website}/moved"]
calls = [http_request(method="GET", url=u) for u in urls]
for u, call in zip(urls, calls):
    try:
        page = await call
        print(page["status"], page["body"])
    except Exception as error:
        print("failed", u)""")
    printed = research(monkeypatch, model, [])
    assert printed.splitlines() == [f"failed {website}/closed", *["200 <p>The Verve+</p>"] * 2]
    _, tools, prompt = model.requests[0]
    assert tools == {"http_request", "programmatic_tool_caller", "retrieve_context"}
    assert web_tools.READ_WITH_HTTP_REQUEST in prompt and web_tools.EACH_CALL in prompt
    assert "crawl4ai" not in prompt and "quickwit" not in prompt
