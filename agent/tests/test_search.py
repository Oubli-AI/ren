"""Offline tests for the browser search fan-out (Brave + the Strands search agent).

Brave fixtures mirror test_discover.py.
"""
import asyncio
import copy
import json
from typing import Any, override

import httpx
import pytest
from fastapi import FastAPI
from strands.models import Model

from agent.api.core import brave_search as bs
from agent.api.core import search_agent as sa
from agent.api.endpoints import search as search_ep

WEB = {"type": "search_result", "title": "Lectric eBikes", "url": "https://lectricebikes.com/", "description": "Discover",
       "profile": {"name": "Lectric eBikes", "img": "https://imgs.search.brave.com/l"}, "page_age": "2026-01-01T00:00:00"}
NEWS = {"type": "news_result", "title": "Honda unveiled an e-MTB", "url": "https://electrek.co/2026/09/22/honda",
        "description": "Honda", "profile": {"name": "Electrek"}}
VIDEO = {"type": "video_result", "url": "https://www.youtube.com/watch?v=T5-2", "title": "Best Ebikes",
         "description": "Review", "video": {"duration": "16:19", "creator": "TailHappyTV", "publisher": "YouTube"}}
IMAGE = {"type": "image_result", "title": "EB3s", "url": "https://www.amazon.com/electric-bike", "source": "amazon.com",
         "thumbnail": {"src": "https://imgs.search.brave.com/i"}, "properties": {"url": "https://m.media/71X.jpg", "width": 1600, "height": 1600}}
PLACE = {"type": "location_result", "id": "loc123", "title": "Mike's Bikes", "url": "https://mikesbikes.com/sf",
         "coordinates": [37.77, -122.41], "rating": {"ratingValue": 4.5, "reviewCount": 321}}


@pytest.fixture(autouse=True)
def semantic_scholar_is_busy(monkeypatch) -> None:
    """Semantic Scholar needs no key, so without this every search here would reach it."""
    from agent.api.core import web_search

    async def limited(*_args):
        raise web_search.WebSearchError("rate_limited", "Too Many Requests", status=429)

    monkeypatch.setattr(web_search, "_request", limited)


def fake_brave():
    def respond(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/res/v1")
        table = {
            "/news/search": {"results": [NEWS]},
            "/videos/search": {"results": [VIDEO]},
            "/images/search": {"results": [IMAGE]},
            "/web/search": {"web": {"results": [WEB]}, "discussions": {"results": []}, "mixed": {}},
            "/local/place_search": {"type": "locations", "results": [PLACE]},
        }
        return httpx.Response(200, json=table[path])
    return httpx.MockTransport(respond)


def brave_client() -> bs.BraveClient:
    return bs.BraveClient("test-key", transport=fake_brave(), limiter=bs.RateLimiter(1000))


ANSWERS_SSE = (
    'data: {"model": "brave", "choices": [{"delta": {"content": "The Bambino Plus "}}]}\n\n'
    'data: {"model": "brave", "choices": [{"delta": {"content": "heats in 3 seconds."}}]}\n\n'
    'data: {"model": "brave", "choices": [{"delta": {"content": "<citation>{\\"number\\": 1, \\"url\\": '
    '\\"https://www.breville.com/bes500\\", \\"snippet\\": \\"ThermoJet heating\\"}</citation>"}}]}\n\n'
    'data: {"model": "brave", "choices": [{"delta": {}, "finish_reason": "stop"}]}\n\n'
    'data: [DONE]\n\n'
)


def answers(key: str | None = "answers-key", recorded: list[dict] | None = None) -> bs.BraveAnswersClient:
    """Brave Answers over a recorded SSE body shaped like the documented chat.completion.chunk stream."""
    def respond(request: httpx.Request) -> httpx.Response:
        if recorded is not None:
            recorded.append(json.loads(request.content))
        return httpx.Response(200, text=ANSWERS_SSE, headers={"content-type": "text/event-stream"})
    return bs.BraveAnswersClient(key, transport=httpx.MockTransport(respond), limiter=bs.RateLimiter(1000))


@pytest.fixture(autouse=True)
def _offline_answers(monkeypatch):
    """No test reaches Brave Answers unless it installs a client. These tests drive the Brave engine, which
    ``RON_BRAVE_TOOLS=1`` turns on."""
    from agent.api.core import brave_answers_tool

    monkeypatch.setenv("RON_BRAVE_TOOLS", "1")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", answers(None))
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", None)
    monkeypatch.setattr(sa.app_config, "QUICKWIT_URL", "")
    # Search on another provider than Mistral, the default; the Mistral 5 Nano tests set RON_SEARCH_PROVIDER back.
    for module in (sa.app_config, sa, search_ep):
        monkeypatch.setattr(module, "RON_SEARCH_PROVIDER", "nim")
        monkeypatch.setattr(module, "RON_SEARCH_AGENT_MODEL", "z-ai/glm-5.3-flash")
        monkeypatch.setattr(module, "RON_SEARCH_SHOPPING_MODEL", "z-ai/glm-5.3-flash")
    sa.clear_search_sessions()


SCHOLARLY_HIT = {
    "title": "Regenerative braking in electric bicycles", "url": "https://doi.org/10.1/x", "venue": "Applied Energy",
    "authors": ["A. Rider", "B. Wheel"], "published": "2024-03-01T00:00:00Z", "type": "article", "topic": "Electric Vehicles",
    "cited_by_count": 12, "abstract": "Energy recovered while braking.", "pdf_url": "https://example.org/x.pdf",
}
ENTERTAINMENT_HIT = {"title": "Tons of Money (1924 film)", "url": "https://en.wikipedia.org/wiki/Tons_of_Money_(1924_film)",
                     "kind": "film", "summary": "A 1924 British silent comedy film.", "text": "…"}
PAGE_HIT = {"url": "https://bikes.example/guide", "site": "bikes.example", "title": "E-bike guide", "summary": "How to pick one.",
            "crawled": "2026-09-14T00:00:00Z", "news": False}
STORY_HIT = {**PAGE_HIT, "url": "https://news.example/old", "site": "news.example", "title": "E-bikes on the Beltline", "news": True}
SITE_HIT = {"url": "https://www.trekbikes.com/", "site": "trekbikes.com", "title": "Trek", "sitelinks": 21}


@pytest.fixture
def quickwit(monkeypatch) -> list[tuple[str, dict]]:
    """Quickwit's Elasticsearch ``_search`` answering one document for each index."""
    from agent.api.core import web_search

    asked: list[tuple[str, dict]] = []

    async def post(url, headers, body, params=None):
        asked.append((url, body))
        source = {"scholarly": SCHOLARLY_HIT, "entertainment": ENTERTAINMENT_HIT, "sites": SITE_HIT,
                  "web*": STORY_HIT if "bool" in body["query"] else PAGE_HIT}[url.split("/")[-2]]
        return {"hits": {"total": {"value": 1, "relation": "eq"}, "hits": [{"_index": "x", "_score": 9.1, "_source": source}]}}

    monkeypatch.setattr(sa.app_config, "QUICKWIT_URL", "http://quickwit:7280")
    monkeypatch.setattr(web_search, "_post", post)
    return asked


def test_quickwit_sections_are_ranked_and_keep_what_the_page_shows(quickwit):
    from agent.api.core.web_search import run_feed_section

    async def section(kind):
        return await run_feed_section(brave_client(), bs.SectionRequest(kind=kind, q="electric bikes", count=50), None, "US")

    scholarly, entertainment = asyncio.run(section("scholarly")), asyncio.run(section("entertainment"))
    assert [url for url, _ in quickwit] == ["http://quickwit:7280/api/v1/_elastic/scholarly/_search",
                                            "http://quickwit:7280/api/v1/_elastic/entertainment/_search"]
    assert quickwit[0][1] == {"query": {"multi_match": {"query": "electric bikes", "fields": ["title", "abstract", "authors", "topic"],
                                                        "operator": "AND"}},
                              "sort": ["_score"], "size": 50}
    [paper], [film] = scholarly.items, entertainment.items
    assert (paper.kind, paper.source, paper.author, paper.published) == (
        "scholarly", "Applied Energy", "A. Rider, B. Wheel", "2024-03-01")
    assert paper.work == {"type": "article", "topic": "Electric Vehicles", "cited_by_count": 12, "pdf_url": "https://example.org/x.pdf",
                          "database": "OpenAlex"}
    assert (film.kind, film.description, film.work) == ("entertainment", "A 1924 British silent comedy film.", {"type": "film"})


def test_the_engine_finds_websites_and_older_news(quickwit):
    from agent.api.core.web_search import run_web_section

    async def section(kind):
        return await run_web_section(bs.SectionRequest(kind=kind, q="Trek", count=20), None, "US")

    web, news = asyncio.run(section("web")), asyncio.run(section("news"))
    pages = {"multi_match": {"query": "Trek", "fields": ["title", "site", "text"], "operator": "AND"}}
    engine = "http://quickwit:7280/api/v1/_elastic"
    assert sorted(quickwit, key=lambda asked: (asked[0], asked[1]["size"])) == [
        (f"{engine}/sites/_search", {"query": {"match": {"names": "Trek"}}, "sort": [{"sitelinks": "desc"}], "size": 1}),
        (f"{engine}/web*/_search", {"query": pages, "sort": ["_score"], "size": 20}),
        (f"{engine}/web*/_search", {"query": {"bool": {"must": [pages], "filter": [{"term": {"news": "true"}}]}},
                                   "sort": ["_score"], "size": 20})]
    assert [(item.kind, item.title, item.source, item.age) for item in web.items] == [
        ("web", "Trek", "trekbikes.com", None), ("web", "E-bike guide", "bikes.example", "Saved Sep 14, 2026")]
    assert [(item.kind, item.title) for item in news.items] == [("article", "E-bikes on the Beltline")]


def test_scholarly_puts_semantic_scholar_first_and_says_when_it_fails(monkeypatch, quickwit):
    from agent.api.core import web_search

    paper = {"paperId": "p1", "title": "Graphene in a field", "url": "https://www.semanticscholar.org/paper/p1", "externalIds": {},
             "abstract": None, "venue": "", "year": 2021, "publicationDate": None, "authors": [{"authorId": "1", "name": "A. Rider"}],
             "citationCount": 3, "openAccessPdf": {"url": ""}, "publicationTypes": None, "fieldsOfStudy": ["Physics"]}
    same = {**paper, "title": "The same paper", "externalIds": {"DOI": SCHOLARLY_HIT["url"].removeprefix("https://doi.org/").upper()}}
    asked = []

    async def request(method, url, headers, body, params):
        asked.append((method, url, headers, params["query"], params["limit"]))
        return {"total": 2, "offset": 0, "data": [paper, same]}

    async def section():
        return await web_search.run_feed_section(brave_client(), bs.SectionRequest(kind="scholarly", q="graphene", count=50), None, "US")

    monkeypatch.setattr(web_search, "_request", request)
    monkeypatch.setattr(sa.app_config, "SEMANTIC_SCHOLAR_API_KEY", "key")
    asyncio.run(section())
    monkeypatch.setattr(sa.app_config, "SEMANTIC_SCHOLAR_API_KEY", None)
    found = asyncio.run(section())
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    assert asked == [("GET", url, {"x-api-key": "key"}, "graphene", "50"), ("GET", url, {}, "graphene", "50")], "it needs no key"
    assert [(item.title, item.work["database"]) for item in found.items] == [
        ("Graphene in a field", "Semantic Scholar"), ("The same paper", "Semantic Scholar")], "one row for a paper both have"
    assert (found.items[0].published, found.items[0].author, found.items[0].work["pdf_url"], found.error) == ("2021", "A. Rider", None, None)

    async def limited(*_args):
        raise web_search.WebSearchError("rate_limited", "Too Many Requests", status=429)

    monkeypatch.setattr(web_search, "_request", limited)
    left = asyncio.run(section())
    assert left.status == "ok" and [item.work["database"] for item in left.items] == ["OpenAlex"]
    assert left.error and left.error["code"] == "rate_limited"


def test_the_agents_tool_calls_and_quickwit_results_reach_the_page():
    use = {"toolUseId": "t1", "name": "quickwit_search", "input": {"index": "scholarly", "body": {"query": {"match": {"title": "ebike"}}}}}
    assert sa.normalize_strands_chunk({"message": {"role": "assistant", "content": [{"text": "Looking."}, {"toolUse": use}]}}) == [
        {"type": "tool_use", "id": "t1", "name": "quickwit_search", "input": use["input"]}]
    text = {"text": json.dumps({"hits": {"hits": [{"_source": SCHOLARLY_HIT}]}})}
    result = {"toolUseId": "t1", "status": "success", "content": [text, {"image": {"format": "png", "source": {"bytes": b"x"}}}]}
    step, sources = sa.normalize_strands_chunk({"message": {"role": "user", "content": [{"toolResult": result}]}})
    assert step == {"type": "tool_result", "id": "t1", "status": "success", "output": [text]}
    assert sources["type"] == "sources" and sources["results"][0]["url"] == SCHOLARLY_HIT["url"]
    assert sources["results"][0]["snippet"] == "Energy recovered while braking."


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for chunk in text.split("\n\n"):
        lines = [line for line in chunk.splitlines() if line.strip()]
        if not lines:
            continue
        event = next((line.removeprefix("event: ") for line in lines if line.startswith("event: ")), None)
        data = next((line.removeprefix("data: ") for line in lines if line.startswith("data: ")), None)
        if event and data:
            events.append((event, json.loads(data)))
    return events


# --- request builders -------------------------------------------------------


def test_agent_request_preset_with_model_override():
    request = sa.build_agent_request("best ebikes", "medium")
    assert request["preset"] == "medium" and request["model"] == sa.RON_SEARCH_AGENT_MODEL
    assert request["provider"] == "nim" and request["effort"] == "high"
    assert request["stream"] is True and request["input"] == "best ebikes"
    assert "tools" not in request


def test_shopping_request_unrestricted_online_and_local_by_default():
    request = sa.build_shopping_request("ebike")
    assert "preset" not in request
    assert request["model"] == sa.RON_SEARCH_SHOPPING_MODEL
    assert request["provider"] == "nim"
    # Unrestricted by default so both online retailers and brick-and-mortar stores are returned.
    assert request["domains"] == []
    # Explicit domain list is still carried when passed.
    assert sa.build_shopping_request("ebike", domains=["amazon.com", "rei.com"])["domains"] == ["amazon.com", "rei.com"]


def test_native_strands_harness_configs_and_progressive_efforts(monkeypatch, tmp_path):
    from strands.models.openai import OpenAIModel

    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test-key")
    monkeypatch.setenv("RON_BRAVE_TOOLS", "0")
    monkeypatch.setattr(sa.app_config, "XAI_API_KEY", "set")

    expected_efforts = {"fast": "low", "low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh"}
    for level, config_effort in expected_efforts.items():
        cfg = sa.load_search_harness_config(level)
        assert cfg["model"] == "mistral/mistral-5-flash"
        assert cfg["effort"] == config_effort
        assert cfg["instructions"] and len(cfg["instructions"]) > 80
        assert "xAI" not in cfg["instructions"] and "x_search" not in cfg["instructions"]
        assert cfg["agentConfig"] == {}

        agent = sa.create_search_agent(
            level,  # type: ignore[arg-type]
            session_id=f"test-{level}",
            session_dir=tmp_path,
        )
        assert type(agent.model) is OpenAIModel
        assert agent.model.config["model_id"] == "z-ai/glm-5.3-flash"
        assert not any(name.startswith("x_") for name in agent.tool_names)
        assert {"subagent", "shopping", "use_skill"} <= set(agent.tool_names)
        assert "manage_background_task" in set(agent.tool_names)
        assert {"research_agent", "http_request", "web_fetch"} <= set(agent.tool_names)
        assert not any(name.startswith("brave_") for name in agent.tool_names)
        assert "brave_" not in cfg["instructions"]
        assert agent._session_manager is not None

    shop_cfg = sa.load_search_harness_config("shopping")
    assert shop_cfg["model"] == "mistral/mistral-5-flash"
    assert "xAI" not in shop_cfg["instructions"]
    assert shop_cfg["effort"] == "medium"
    assert shop_cfg["session"] is False
    shop_agent = sa.build_shopping_harness(location={"location": "Seattle, WA"}, country="US")
    assert type(shop_agent.model) is OpenAIModel
    assert shop_agent.model.config["model_id"] == "z-ai/glm-5.3-flash"
    assert "research_agent" in shop_agent.tool_names
    assert "Seattle, WA" in (shop_agent.system_prompt or "")


# --- SSE parsing ------------------------------------------------------------


# --- HTTP surface ------------------------------------------------------------


def app_with(brave) -> FastAPI:
    app = FastAPI()
    app.include_router(search_ep.router)
    app.state.brave_client = brave
    return app


def fake_stream_agent(recorded: list[dict], fail_prefix: str | None = None):
    async def fake(request, **kwargs):
        recorded.append(request)
        if fail_prefix and (("preset" in request) == (fail_prefix == "agent")):
            raise sa.SearchAgentError("upstream", "agent blew up", status=502)
        yield {"type": "delta", "text": "answer chunk"}
        yield {"type": "sources", "results": [{"title": "S", "url": "https://s.co"}]}
        yield {"type": "done", "usage": {"total_tokens": 7}, "model": request["model"], "incomplete": False}
    return fake


def test_stream_endpoint_fans_out_all_sources(monkeypatch, quickwit):
    recorded: list[dict] = []
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(search_ep, "stream_agent", fake_stream_agent(recorded))

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            response = await http.post("/search/stream", json={"q": "electric bikes", "level": "medium"})
            assert response.status_code == 200
            return parse_sse(response.text)

    events = asyncio.run(scenario())
    by_name: dict[str, list[dict]] = {}
    for name, data in events:
        by_name.setdefault(name, []).append(data)

    assert by_name["meta"][0]["level"] == "medium"
    assert by_name["meta"][0]["model"] == sa.RON_SEARCH_AGENT_MODEL
    sections = {s["kind"]: s for s in by_name["section"]}
    assert set(sections) == {"web", "news", "videos", "images", "places", "scholarly", "entertainment"}
    assert all(s["status"] == "ok" for s in sections.values())
    assert sections["web"]["items"][0]["kind"] == "web" and sections["places"]["items"][0]["kind"] == "place"
    assert by_name["agent.delta"][0]["text"] == "answer chunk"
    assert by_name["agent.sources"][0]["results"][0]["url"] == "https://s.co"
    assert by_name["shopping.delta"] and by_name["agent.done"] and by_name["shopping.done"]
    assert by_name["done"][0]["duration_ms"] >= 0
    # The keys never leave the process.
    assert "mistral-test" not in json.dumps(events) and "test-key" not in json.dumps(events)

    # Both agent calls went through the real builders.
    assert len(recorded) == 2
    agent_request = next(r for r in recorded if "preset" in r)
    shopping_request = next(r for r in recorded if "preset" not in r)
    assert agent_request["preset"] == "medium" and agent_request["model"] == sa.RON_SEARCH_AGENT_MODEL
    assert shopping_request["model"] == sa.RON_SEARCH_SHOPPING_MODEL


def test_stream_endpoint_isolates_source_failures(monkeypatch):
    recorded: list[dict] = []
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(search_ep, "stream_agent", fake_stream_agent(recorded, fail_prefix="agent"))

    async def scenario():
        brave = bs.BraveClient("test-key", limiter=bs.RateLimiter(1000), transport=httpx.MockTransport(
            lambda request: httpx.Response(429, json={"error": {"detail": "slow down"}})))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave)),
                                     base_url="http://test") as http:
            response = await http.post("/search/stream", json={"q": "ebikes"})
            assert response.status_code == 200
            return parse_sse(response.text)

    events = asyncio.run(scenario())
    by_name: dict[str, list[dict]] = {}
    for name, data in events:
        by_name.setdefault(name, []).append(data)
    # Brave and Semantic Scholar rate-limited, Quickwit not set up, main agent blew up — shopping still streamed.
    assert {s["kind"]: s["error"]["code"] for s in by_name["section"]} == {
        **dict.fromkeys(("web", "news", "videos", "images", "places", "scholarly"), "rate_limited"),
        "entertainment": "not_configured"}
    agent_errors = [e for e in by_name["source_error"] if e["source"] == "agent"]
    assert agent_errors and agent_errors[0]["code"] == "upstream"
    assert by_name["shopping.delta"] and by_name["done"]


def test_stream_endpoint_validates_level_and_keys(monkeypatch):
    monkeypatch.setattr(search_ep, "XAI_API_KEY", None)
    monkeypatch.setattr(sa.app_config, "XAI_API_KEY", None)
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", None)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            bad = await http.post("/search/stream", json={"q": "x", "level": "ludicrous"})
            assert bad.status_code == 422 and bad.json()["detail"]["code"] == "invalid_level"
        # Neither key configured -> 503 before any event.
        no_keys = bs.BraveClient(None, limiter=bs.RateLimiter(1000))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(no_keys)),
                                     base_url="http://test") as http:
            response = await http.post("/search/stream", json={"q": "x"})
            assert response.status_code == 503 and response.json()["detail"]["code"] == "not_configured"

    asyncio.run(scenario())


def test_search_status(monkeypatch):
    from agent.api.core import brave_answers_tool

    monkeypatch.setattr(search_ep, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", answers())

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            response = await http.get("/search/status")
            assert response.status_code == 200
            return response.json()

    body = asyncio.run(scenario())
    assert body["configured"] == {"brave": True, "sections": True, "xai": True, "answers": True,
                                  "search_provider": True}
    assert body["engine"] == "brave"
    assert body["provider"] == "nim"
    assert body["levels"] == list(sa.SEARCH_LEVELS)
    assert body["reasoning_efforts"] == dict(sa.LEVEL_REASONING_EFFORT)
    assert body["models"] == {"agent": sa.RON_SEARCH_AGENT_MODEL, "shopping": sa.RON_SEARCH_SHOPPING_MODEL}
    assert body["shopping_domains"] == []


def test_new_search_is_brave_answers_plus_glm_shopping_and_follow_up_is_the_glm_agent(monkeypatch):
    from strands.types._events import ToolStreamEvent

    from agent.api.core import brave_answers_tool

    asked: list[dict] = []
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", answers(recorded=asked))

    SHOPPING_REPORT = (
        "### Online Retailers\n"
        "- [Seattle Coffee Gear — Breville Bambino Plus ($499.95)](https://www.seattlecoffeegear.com/breville-bambino-plus)\n\n"
        "### Brick-and-Mortar & Local Stores\n"
        "- [Sur La Table Downtown](https://www.surlatable.com/stores/seattle) — 90 Pike St, Seattle, WA 98101 · 4.7/5 stars · (206) 622-0722\n"
    )

    class FakeShoppingAgent:
        async def stream_async(self, prompt: str):
            yield {"data": SHOPPING_REPORT}

    built: list[dict] = []

    def fake_shopping_harness(spec=None, **kwargs):
        built.append(kwargs)
        return FakeShoppingAgent()

    monkeypatch.setattr(sa, "build_shopping_harness", fake_shopping_harness)

    class FakeSearchAgent:
        def __init__(self):
            self.prompts: list[str] = []
            self.messages: list[dict] = []

        async def stream_async(self, prompt: str):
            self.prompts.append(prompt)
            yield {"data": f"Follow-up answer for: {prompt}"}
            tool_use = {"name": "shopping", "toolUseId": "sub-1", "input": {"agent_type": "shopping"}}
            yield ToolStreamEvent(tool_use, {"data": SHOPPING_REPORT})  # type: ignore[arg-type]

    fake_agent = FakeSearchAgent()
    fake_entry = sa._SearchSessionEntry(fake_agent, "high")  # type: ignore[arg-type]
    created: list[str] = []

    def fake_session(session_id, level, **kwargs):
        created.append(session_id)
        return fake_agent, fake_entry

    monkeypatch.setattr(sa, "get_or_create_search_session", fake_session)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            initial = await http.post(
                "/search/stream",
                json={"q": "breville bambino plus", "level": "high", "session_id": "sess-42"},
            )
            assert initial.status_code == 200
            initial_events = parse_sse(initial.text)
            assert created == []  # the model agent is not built for a new search

            follow = await http.post(
                "/search/stream",
                json={
                    "q": "Does it have a 3-way solenoid valve?",
                    "level": "high",
                    "session_id": "sess-42",
                    "follow_up": True,
                },
            )
            assert follow.status_code == 200
            follow_events = parse_sse(follow.text)
            return initial_events, follow_events

    initial_events, follow_events = asyncio.run(scenario())
    by_initial: dict[str, list[dict]] = {}
    for name, data in initial_events:
        by_initial.setdefault(name, []).append(data)

    assert by_initial["meta"][0]["session_id"] == "sess-42"
    assert by_initial["meta"][0]["provider"] == "nim"
    assert len(by_initial["section"]) == 7 and "source_error" not in by_initial
    # The answer is the Brave Answers stream itself: the documented body, its text and its citation.
    assert asked[0]["messages"] == [{"role": "user", "content": "breville bambino plus"}] and asked[0]["stream"] is True
    assert "".join(e["text"] for e in by_initial["agent.delta"]) == "The Bambino Plus heats in 3 seconds."
    assert by_initial["agent.citation"] == [{"url": "https://www.breville.com/bes500", "title": "breville.com"}]
    assert by_initial["agent.sources"][0]["results"][0]["snippet"] == "ThermoJet heating"
    assert by_initial["agent.done"][0]["model"] == "brave/brave"
    # Shopping is the default shopping agent, run directly.
    assert built and built[0]["provider"] == "nim" and built[0]["model_id"] == "z-ai/glm-5.3-flash"
    assert by_initial["shopping.done"][0]["model"] == "nim/z-ai/glm-5.3-flash"
    shopping_sources = [item for batch in by_initial.get("shopping.sources", []) for item in batch["results"]]
    kinds = {item["url"]: item.get("kind") for item in shopping_sources}
    assert kinds.get("https://www.seattlecoffeegear.com/breville-bambino-plus") == "online"
    assert kinds.get("https://www.surlatable.com/stores/seattle") == "local"

    by_follow: dict[str, list[dict]] = {}
    for name, data in follow_events:
        by_follow.setdefault(name, []).append(data)

    # A follow-up skips the Brave sections and runs the GLM agent, which starts from the answered turn.
    assert "section" not in by_follow and created == ["sess-42"]
    assert by_follow["meta"][0]["session_id"] == "sess-42" and by_follow["meta"][0]["follow_up"] is True
    assert fake_agent.messages == [
        {"role": "user", "content": [{"text": "breville bambino plus"}]},
        {"role": "assistant", "content": [{"text": "The Bambino Plus heats in 3 seconds."}]},
    ]
    assert fake_agent.prompts == ["Does it have a 3-way solenoid valve?"]
    assert "Follow-up answer for: Does it have a 3-way solenoid valve?" in by_follow["agent.delta"][0]["text"]
    assert by_follow["agent.done"][0]["model"] == "nim/z-ai/glm-5.3-flash" and by_follow["agent.done"][0]["effort"] == "high"
    # Its shopping subagent still streams into the shopping lane.
    assert by_follow["shopping.delta"] and by_follow["shopping.done"][0]["model"] == "nim/z-ai/glm-5.3-flash"


def test_a_failing_answer_lane_does_not_stop_shopping(monkeypatch):
    from agent.api.core import brave_answers_tool

    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": {"code": "RATE_LIMITED", "detail": "slow down"}})

    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", bs.BraveAnswersClient(
        "answers-key", transport=httpx.MockTransport(refuse), limiter=bs.RateLimiter(1000)))

    class FakeShoppingAgent:
        async def stream_async(self, prompt: str):
            yield {"data": "- [REI](https://www.rei.com/p)"}

    monkeypatch.setattr(sa, "build_shopping_harness", lambda spec=None, **kwargs: FakeShoppingAgent())

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            return parse_sse((await http.post("/search/stream", json={"q": "tents"})).text)

    by_name: dict[str, list[dict]] = {}
    for name, data in asyncio.run(scenario()):
        by_name.setdefault(name, []).append(data)
    assert [(e["source"], e["code"]) for e in by_name["source_error"]] == [("agent", "rate_limited")]
    assert by_name["shopping.delta"] and by_name["shopping.done"] and by_name["done"]


# --- Search on Mistral 5 Nano with Crawl4AI ---------------------------------------


SITES = [{"section": "web", "address": "https://trek.com/verve"}, {"section": "news", "address": "https://news.example/e-bikes"}]
#: Crawl4AI takes a page with almost no text for a refusal.
TEXT = "<p>" + "Every bike here has been ridden to work and back in all weathers. " * 5 + "</p>"
PAGES = {
    "https://trek.com/verve": """<html><head><title>Verve+</title><meta name="description" content="The bike.">
        <meta property="og:image" content="https://trek.com/verve.jpg"></head><body>""" + TEXT + """<a href="/cart">Your cart</a>
        <a href="https://bikes.example/guide#top">Read the e-bikes guide</a></body></html>""",
    "https://bikes.example/guide": "<html><head><title>The guide again</title></head></html>",
    "https://news.example/e-bikes": """<html><head><title>E-bikes, the latest</title></head><body>""" + TEXT + """
        <a href="http://news.example/rules">New rules for e-bikes</a><a href="/weather">Rain in the valley today</a></body></html>""",
    "https://news.example/rules": """<html><head><title>E-bike rules change</title><meta name="description" content="New rules.">
        <meta property="article:published_time" content="2026-12-20"></head></html>""",
}


class Nano(Model):
    """Mistral 5 Nano's part, scripted: it names the websites, then writes the answer. Keeps each request it got."""

    def __init__(self) -> None:
        self.requests: list[tuple[list[Any], dict[str, Any], str]] = []
        self.refusal: Exception | None = None

    @override
    def update_config(self, **model_config: Any) -> None:
        del model_config

    @override
    def get_config(self) -> dict[str, Any]:
        return {"model_id": "mistral-5-nano"}

    @override
    async def structured_output(self, *args: Any, **kwargs: Any):
        raise NotImplementedError
        yield {}

    @override
    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.requests.append((copy.deepcopy(messages), {spec["name"]: spec for spec in tool_specs or ()}, str(system_prompt)))
        if self.refusal:
            raise self.refusal
        last = json.dumps(messages[-1])
        yield {"messageStart": {"role": "assistant"}}
        if "toolResult" in last or "Does it fold?" in last:
            yield {"contentBlockDelta": {"delta": {"text": "Yes, it does." if "Does it fold?" in last
                                                   else "The Verve+ is best, says [Trek](https://trek.com/verve)."}}}
        else:
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": "s1", "name": "search_sites"}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(
                {"query": "best e-bikes", "sites": SITES, "places": "bicycle shop in Salt Lake City"})}}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn" if "toolResult" in last or "Does it fold?" in last else "tool_use"}}
        yield {"metadata": {"usage": {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}, "metrics": {"latencyMs": 1}}}


@pytest.fixture
def websites(monkeypatch, tmp_path):
    """Crawl4AI reads PAGES in place of the web. Returns the addresses it asked for."""
    from crawl4ai import AsyncUrlSeeder
    from crawl4ai.async_crawler_strategy import AsyncHTTPCrawlerStrategy
    from crawl4ai.models import AsyncCrawlResponse
    from crawl4ai.utils import RobotsParser

    from agent.api.core import web_search

    asked: list[str] = []

    def page(url: str) -> tuple[int, str]:
        asked.append(url)
        return (200, PAGES[url]) if url in PAGES else (404, "Not here")

    async def crawl(self, url, config=None, **kwargs):
        status, html = page(url)
        return AsyncCrawlResponse(html=html, response_headers={"content-type": "text/html"}, status_code=status)

    async def send(self, request):
        status, html = page(str(request.url))
        return httpx.Response(status, html=html, request=request)

    async def public(url):
        if "127.0.0.1" in url or not url.startswith("https://"):
            raise web_search.NonRetryableSourceError("Source must resolve exclusively to public addresses")
        return "", ""

    async def can_fetch(self, url, user_agent="*"):
        assert user_agent == "Oubli"
        return "closed.example" not in url

    monkeypatch.setenv("CRAWL4_AI_BASE_DIRECTORY", str(tmp_path))
    async def uncached(self, kind, url):
        return None

    monkeypatch.setattr(AsyncUrlSeeder, "_cache_get", uncached)
    monkeypatch.setattr(AsyncHTTPCrawlerStrategy, "crawl", crawl)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", send)
    monkeypatch.setattr(web_search, "public_address", public)
    monkeypatch.setattr(RobotsParser, "can_fetch", can_fetch)
    return asked


@pytest.fixture
def nano(monkeypatch, tmp_path, websites):
    """The search on Mistral 5 Nano, with the websites and OpenStreetMap answered here."""
    from agent.api.core import web_search

    model = Nano()
    monkeypatch.setattr(sa, "build_model", lambda *args, **kwargs: model)
    for module in (sa.app_config, sa, search_ep):
        monkeypatch.setattr(module, "RON_SEARCH_PROVIDER", "mistral")
        monkeypatch.setattr(module, "RON_SEARCH_AGENT_MODEL", "mistral-5-nano")
        monkeypatch.setattr(module, "RON_SEARCH_SHOPPING_MODEL", "mistral-5-nano")
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
    monkeypatch.setattr(sa.app_config, "SEARCH_SESSIONS_DIR", tmp_path)
    monkeypatch.setattr(sa, "agent_memory", lambda *_: ())
    saved: list[tuple[str, bool]] = []

    async def save(items, *, news):
        saved.extend((item.url, news) for item in items)

    async def request(method, url, headers, body, params):
        asked.append((method, url, headers, params["query"], params["limit"]))
        return {"total": 2, "offset": 0, "data": [paper, same]}

    async def section():
        return await web_search.run_feed_section(brave_client(), bs.SectionRequest(kind="scholarly", q="graphene", count=50), None, "US")

    monkeypatch.setattr(web_search, "_request", request)
    monkeypatch.setattr(sa.app_config, "SEMANTIC_SCHOLAR_API_KEY", "key")
    asyncio.run(section())
    monkeypatch.setattr(sa.app_config, "SEMANTIC_SCHOLAR_API_KEY", None)
    found = asyncio.run(section())
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    assert asked == [("GET", url, {"x-api-key": "key"}, "graphene", "50"), ("GET", url, {}, "graphene", "50")], "it needs no key"
    assert [(item.title, item.work["database"]) for item in found.items] == [
        ("Graphene in a field", "Semantic Scholar"), ("The same paper", "Semantic Scholar")], "one row for a paper both have"
    assert (found.items[0].published, found.items[0].author, found.items[0].work["pdf_url"], found.error) == ("2021", "A. Rider", None, None)

    async def limited(*_args):
        raise web_search.WebSearchError("rate_limited", "Too Many Requests", status=429)

    monkeypatch.setattr(web_search, "_request", limited)
    left = asyncio.run(section())
    assert left.status == "ok" and [item.work["database"] for item in left.items] == ["OpenAlex"]
    assert left.error and left.error["code"] == "rate_limited"


def test_the_agents_tool_calls_and_quickwit_results_reach_the_page():
    use = {"toolUseId": "t1", "name": "quickwit_search", "input": {"index": "scholarly", "body": {"query": {"match": {"title": "ebike"}}}}}
    assert sa.normalize_strands_chunk({"message": {"role": "assistant", "content": [{"text": "Looking."}, {"toolUse": use}]}}) == [
        {"type": "tool_use", "id": "t1", "name": "quickwit_search", "input": use["input"]}]
    text = {"text": json.dumps({"hits": {"hits": [{"_source": SCHOLARLY_HIT}]}})}
    result = {"toolUseId": "t1", "status": "success", "content": [text, {"image": {"format": "png", "source": {"bytes": b"x"}}}]}
    step, sources = sa.normalize_strands_chunk({"message": {"role": "user", "content": [{"toolResult": result}]}})
    assert step == {"type": "tool_result", "id": "t1", "status": "success", "output": [text]}
    assert sources["type"] == "sources" and sources["results"][0]["url"] == SCHOLARLY_HIT["url"]
    assert sources["results"][0]["snippet"] == "Energy recovered while braking."


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for chunk in text.split("\n\n"):
        lines = [line for line in chunk.splitlines() if line.strip()]
        if not lines:
            continue
        event = next((line.removeprefix("event: ") for line in lines if line.startswith("event: ")), None)
        data = next((line.removeprefix("data: ") for line in lines if line.startswith("data: ")), None)
        if event and data:
            events.append((event, json.loads(data)))
    return events


# --- request builders -------------------------------------------------------


def test_agent_request_preset_with_model_override():
    request = sa.build_agent_request("best ebikes", "medium")
    assert request["preset"] == "medium" and request["model"] == sa.RON_SEARCH_AGENT_MODEL
    assert request["provider"] == "nim" and request["effort"] == "high"
    assert request["stream"] is True and request["input"] == "best ebikes"
    assert "tools" not in request


def test_shopping_request_unrestricted_online_and_local_by_default():
    request = sa.build_shopping_request("ebike")
    assert "preset" not in request
    assert request["model"] == sa.RON_SEARCH_SHOPPING_MODEL
    assert request["provider"] == "nim"
    # Unrestricted by default so both online retailers and brick-and-mortar stores are returned.
    assert request["domains"] == []
    # Explicit domain list is still carried when passed.
    assert sa.build_shopping_request("ebike", domains=["amazon.com", "rei.com"])["domains"] == ["amazon.com", "rei.com"]


def test_native_strands_harness_configs_and_progressive_efforts(monkeypatch, tmp_path):
    from strands.models.openai import OpenAIModel

    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test-key")
    monkeypatch.setenv("RON_BRAVE_TOOLS", "0")
    monkeypatch.setattr(sa.app_config, "XAI_API_KEY", "set")

    expected_efforts = {"fast": "low", "low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh"}
    for level, config_effort in expected_efforts.items():
        cfg = sa.load_search_harness_config(level)
        assert cfg["model"] == "mistral/mistral-5-flash"
        assert cfg["effort"] == config_effort
        assert cfg["instructions"] and len(cfg["instructions"]) > 80
        assert "xAI" not in cfg["instructions"] and "x_search" not in cfg["instructions"]
        assert cfg["agentConfig"] == {}

        agent = sa.create_search_agent(
            level,  # type: ignore[arg-type]
            session_id=f"test-{level}",
            session_dir=tmp_path,
        )
        assert type(agent.model) is OpenAIModel
        assert agent.model.config["model_id"] == "z-ai/glm-5.3-flash"
        assert not any(name.startswith("x_") for name in agent.tool_names)
        assert {"subagent", "shopping", "use_skill"} <= set(agent.tool_names)
        assert "manage_background_task" in set(agent.tool_names)
        assert {"research_agent", "http_request", "web_fetch"} <= set(agent.tool_names)
        assert not any(name.startswith("brave_") for name in agent.tool_names)
        assert "brave_" not in cfg["instructions"]
        assert agent._session_manager is not None

    shop_cfg = sa.load_search_harness_config("shopping")
    assert shop_cfg["model"] == "mistral/mistral-5-flash"
    assert "xAI" not in shop_cfg["instructions"]
    assert shop_cfg["effort"] == "medium"
    assert shop_cfg["session"] is False
    shop_agent = sa.build_shopping_harness(location={"location": "Seattle, WA"}, country="US")
    assert type(shop_agent.model) is OpenAIModel
    assert shop_agent.model.config["model_id"] == "z-ai/glm-5.3-flash"
    assert "research_agent" in shop_agent.tool_names
    assert "Seattle, WA" in (shop_agent.system_prompt or "")


# --- SSE parsing ------------------------------------------------------------


# --- HTTP surface ------------------------------------------------------------


def app_with(brave) -> FastAPI:
    app = FastAPI()
    app.include_router(search_ep.router)
    app.state.brave_client = brave
    return app


def fake_stream_agent(recorded: list[dict], fail_prefix: str | None = None):
    async def fake(request, **kwargs):
        recorded.append(request)
        if fail_prefix and (("preset" in request) == (fail_prefix == "agent")):
            raise sa.SearchAgentError("upstream", "agent blew up", status=502)
        yield {"type": "delta", "text": "answer chunk"}
        yield {"type": "sources", "results": [{"title": "S", "url": "https://s.co"}]}
        yield {"type": "done", "usage": {"total_tokens": 7}, "model": request["model"], "incomplete": False}
    return fake


def test_stream_endpoint_fans_out_all_sources(monkeypatch, quickwit):
    recorded: list[dict] = []
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(search_ep, "stream_agent", fake_stream_agent(recorded))

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            response = await http.post("/search/stream", json={"q": "electric bikes", "level": "medium"})
            assert response.status_code == 200
            return parse_sse(response.text)

    events = asyncio.run(scenario())
    by_name: dict[str, list[dict]] = {}
    for name, data in events:
        by_name.setdefault(name, []).append(data)

    assert by_name["meta"][0]["level"] == "medium"
    assert by_name["meta"][0]["model"] == sa.RON_SEARCH_AGENT_MODEL
    sections = {s["kind"]: s for s in by_name["section"]}
    assert set(sections) == {"web", "news", "videos", "images", "places", "scholarly", "entertainment"}
    assert all(s["status"] == "ok" for s in sections.values())
    assert sections["web"]["items"][0]["kind"] == "web" and sections["places"]["items"][0]["kind"] == "place"
    assert by_name["agent.delta"][0]["text"] == "answer chunk"
    assert by_name["agent.sources"][0]["results"][0]["url"] == "https://s.co"
    assert by_name["shopping.delta"] and by_name["agent.done"] and by_name["shopping.done"]
    assert by_name["done"][0]["duration_ms"] >= 0
    # The keys never leave the process.
    assert "mistral-test" not in json.dumps(events) and "test-key" not in json.dumps(events)

    # Both agent calls went through the real builders.
    assert len(recorded) == 2
    agent_request = next(r for r in recorded if "preset" in r)
    shopping_request = next(r for r in recorded if "preset" not in r)
    assert agent_request["preset"] == "medium" and agent_request["model"] == sa.RON_SEARCH_AGENT_MODEL
    assert shopping_request["model"] == sa.RON_SEARCH_SHOPPING_MODEL


def test_stream_endpoint_isolates_source_failures(monkeypatch):
    recorded: list[dict] = []
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(search_ep, "stream_agent", fake_stream_agent(recorded, fail_prefix="agent"))

    async def scenario():
        brave = bs.BraveClient("test-key", limiter=bs.RateLimiter(1000), transport=httpx.MockTransport(
            lambda request: httpx.Response(429, json={"error": {"detail": "slow down"}})))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave)),
                                     base_url="http://test") as http:
            response = await http.post("/search/stream", json={"q": "ebikes"})
            assert response.status_code == 200
            return parse_sse(response.text)

    events = asyncio.run(scenario())
    by_name: dict[str, list[dict]] = {}
    for name, data in events:
        by_name.setdefault(name, []).append(data)
    # Brave and Semantic Scholar rate-limited, Quickwit not set up, main agent blew up — shopping still streamed.
    assert {s["kind"]: s["error"]["code"] for s in by_name["section"]} == {
        **dict.fromkeys(("web", "news", "videos", "images", "places", "scholarly"), "rate_limited"),
        "entertainment": "not_configured"}
    agent_errors = [e for e in by_name["source_error"] if e["source"] == "agent"]
    assert agent_errors and agent_errors[0]["code"] == "upstream"
    assert by_name["shopping.delta"] and by_name["done"]


def test_stream_endpoint_validates_level_and_keys(monkeypatch):
    monkeypatch.setattr(search_ep, "XAI_API_KEY", None)
    monkeypatch.setattr(sa.app_config, "XAI_API_KEY", None)
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", None)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            bad = await http.post("/search/stream", json={"q": "x", "level": "ludicrous"})
            assert bad.status_code == 422 and bad.json()["detail"]["code"] == "invalid_level"
        # Neither key configured -> 503 before any event.
        no_keys = bs.BraveClient(None, limiter=bs.RateLimiter(1000))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(no_keys)),
                                     base_url="http://test") as http:
            response = await http.post("/search/stream", json={"q": "x"})
            assert response.status_code == 503 and response.json()["detail"]["code"] == "not_configured"

    asyncio.run(scenario())


def test_search_status(monkeypatch):
    from agent.api.core import brave_answers_tool

    monkeypatch.setattr(search_ep, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", answers())

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            response = await http.get("/search/status")
            assert response.status_code == 200
            return response.json()

    body = asyncio.run(scenario())
    assert body["configured"] == {"brave": True, "sections": True, "xai": True, "answers": True,
                                  "search_provider": True}
    assert body["engine"] == "brave"
    assert body["provider"] == "nim"
    assert body["levels"] == list(sa.SEARCH_LEVELS)
    assert body["reasoning_efforts"] == dict(sa.LEVEL_REASONING_EFFORT)
    assert body["models"] == {"agent": sa.RON_SEARCH_AGENT_MODEL, "shopping": sa.RON_SEARCH_SHOPPING_MODEL}
    assert body["shopping_domains"] == []


def test_new_search_is_brave_answers_plus_glm_shopping_and_follow_up_is_the_glm_agent(monkeypatch):
    from strands.types._events import ToolStreamEvent

    from agent.api.core import brave_answers_tool

    asked: list[dict] = []
    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", answers(recorded=asked))

    SHOPPING_REPORT = (
        "### Online Retailers\n"
        "- [Seattle Coffee Gear — Breville Bambino Plus ($499.95)](https://www.seattlecoffeegear.com/breville-bambino-plus)\n\n"
        "### Brick-and-Mortar & Local Stores\n"
        "- [Sur La Table Downtown](https://www.surlatable.com/stores/seattle) — 90 Pike St, Seattle, WA 98101 · 4.7/5 stars · (206) 622-0722\n"
    )

    class FakeShoppingAgent:
        async def stream_async(self, prompt: str):
            yield {"data": SHOPPING_REPORT}

    built: list[dict] = []

    def fake_shopping_harness(spec=None, **kwargs):
        built.append(kwargs)
        return FakeShoppingAgent()

    monkeypatch.setattr(sa, "build_shopping_harness", fake_shopping_harness)

    class FakeSearchAgent:
        def __init__(self):
            self.prompts: list[str] = []
            self.messages: list[dict] = []

        async def stream_async(self, prompt: str):
            self.prompts.append(prompt)
            yield {"data": f"Follow-up answer for: {prompt}"}
            tool_use = {"name": "shopping", "toolUseId": "sub-1", "input": {"agent_type": "shopping"}}
            yield ToolStreamEvent(tool_use, {"data": SHOPPING_REPORT})  # type: ignore[arg-type]

    fake_agent = FakeSearchAgent()
    fake_entry = sa._SearchSessionEntry(fake_agent, "high")  # type: ignore[arg-type]
    created: list[str] = []

    def fake_session(session_id, level, **kwargs):
        created.append(session_id)
        return fake_agent, fake_entry

    monkeypatch.setattr(sa, "get_or_create_search_session", fake_session)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            initial = await http.post(
                "/search/stream",
                json={"q": "breville bambino plus", "level": "high", "session_id": "sess-42"},
            )
            assert initial.status_code == 200
            initial_events = parse_sse(initial.text)
            assert created == []  # the model agent is not built for a new search

            follow = await http.post(
                "/search/stream",
                json={
                    "q": "Does it have a 3-way solenoid valve?",
                    "level": "high",
                    "session_id": "sess-42",
                    "follow_up": True,
                },
            )
            assert follow.status_code == 200
            follow_events = parse_sse(follow.text)
            return initial_events, follow_events

    initial_events, follow_events = asyncio.run(scenario())
    by_initial: dict[str, list[dict]] = {}
    for name, data in initial_events:
        by_initial.setdefault(name, []).append(data)

    assert by_initial["meta"][0]["session_id"] == "sess-42"
    assert by_initial["meta"][0]["provider"] == "nim"
    assert len(by_initial["section"]) == 7 and "source_error" not in by_initial
    # The answer is the Brave Answers stream itself: the documented body, its text and its citation.
    assert asked[0]["messages"] == [{"role": "user", "content": "breville bambino plus"}] and asked[0]["stream"] is True
    assert "".join(e["text"] for e in by_initial["agent.delta"]) == "The Bambino Plus heats in 3 seconds."
    assert by_initial["agent.citation"] == [{"url": "https://www.breville.com/bes500", "title": "breville.com"}]
    assert by_initial["agent.sources"][0]["results"][0]["snippet"] == "ThermoJet heating"
    assert by_initial["agent.done"][0]["model"] == "brave/brave"
    # Shopping is the default shopping agent, run directly.
    assert built and built[0]["provider"] == "nim" and built[0]["model_id"] == "z-ai/glm-5.3-flash"
    assert by_initial["shopping.done"][0]["model"] == "nim/z-ai/glm-5.3-flash"
    shopping_sources = [item for batch in by_initial.get("shopping.sources", []) for item in batch["results"]]
    kinds = {item["url"]: item.get("kind") for item in shopping_sources}
    assert kinds.get("https://www.seattlecoffeegear.com/breville-bambino-plus") == "online"
    assert kinds.get("https://www.surlatable.com/stores/seattle") == "local"

    by_follow: dict[str, list[dict]] = {}
    for name, data in follow_events:
        by_follow.setdefault(name, []).append(data)

    # A follow-up skips the Brave sections and runs the GLM agent, which starts from the answered turn.
    assert "section" not in by_follow and created == ["sess-42"]
    assert by_follow["meta"][0]["session_id"] == "sess-42" and by_follow["meta"][0]["follow_up"] is True
    assert fake_agent.messages == [
        {"role": "user", "content": [{"text": "breville bambino plus"}]},
        {"role": "assistant", "content": [{"text": "The Bambino Plus heats in 3 seconds."}]},
    ]
    assert fake_agent.prompts == ["Does it have a 3-way solenoid valve?"]
    assert "Follow-up answer for: Does it have a 3-way solenoid valve?" in by_follow["agent.delta"][0]["text"]
    assert by_follow["agent.done"][0]["model"] == "nim/z-ai/glm-5.3-flash" and by_follow["agent.done"][0]["effort"] == "high"
    # Its shopping subagent still streams into the shopping lane.
    assert by_follow["shopping.delta"] and by_follow["shopping.done"][0]["model"] == "nim/z-ai/glm-5.3-flash"


def test_a_failing_answer_lane_does_not_stop_shopping(monkeypatch):
    from agent.api.core import brave_answers_tool

    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": {"code": "RATE_LIMITED", "detail": "slow down"}})

    monkeypatch.setattr(sa.app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(brave_answers_tool, "_CLIENT", bs.BraveAnswersClient(
        "answers-key", transport=httpx.MockTransport(refuse), limiter=bs.RateLimiter(1000)))

    class FakeShoppingAgent:
        async def stream_async(self, prompt: str):
            yield {"data": "- [REI](https://www.rei.com/p)"}

    monkeypatch.setattr(sa, "build_shopping_harness", lambda spec=None, **kwargs: FakeShoppingAgent())

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                     base_url="http://test") as http:
            return parse_sse((await http.post("/search/stream", json={"q": "tents"})).text)

    by_name: dict[str, list[dict]] = {}
    for name, data in asyncio.run(scenario()):
        by_name.setdefault(name, []).append(data)
    assert [(e["source"], e["code"]) for e in by_name["source_error"]] == [("agent", "rate_limited")]
    assert by_name["shopping.delta"] and by_name["shopping.done"] and by_name["done"]


# --- Search on Mistral 5 Nano with Crawl4AI ---------------------------------------


SITES = [{"section": "web", "address": "https://trek.com/verve"}, {"section": "news", "address": "https://news.example/e-bikes"}]
#: Crawl4AI takes a page with almost no text for a refusal.
TEXT = "<p>" + "Every bike here has been ridden to work and back in all weathers. " * 5 + "</p>"
PAGES = {
    "https://trek.com/verve": """<html><head><title>Verve+</title><meta name="description" content="The bike.">
        <meta property="og:image" content="https://trek.com/verve.jpg"></head><body>""" + TEXT + """<a href="/cart">Your cart</a>
        <a href="https://bikes.example/guide#top">Read the e-bikes guide</a></body></html>""",
    "https://bikes.example/guide": "<html><head><title>The guide again</title></head></html>",
    "https://news.example/e-bikes": """<html><head><title>E-bikes, the latest</title></head><body>""" + TEXT + """
        <a href="http://news.example/rules">New rules for e-bikes</a><a href="/weather">Rain in the valley today</a></body></html>""",
    "https://news.example/rules": """<html><head><title>E-bike rules change</title><meta name="description" content="New rules.">
        <meta property="article:published_time" content="2026-12-20"></head></html>""",
}


class Nano(Model):
    """Mistral 5 Nano's part, scripted: it names the websites, then writes the answer. Keeps each request it got."""

    def __init__(self) -> None:
        self.requests: list[tuple[list[Any], dict[str, Any], str]] = []
        self.refusal: Exception | None = None

    @override
    def update_config(self, **model_config: Any) -> None:
        del model_config

    @override
    def get_config(self) -> dict[str, Any]:
        return {"model_id": "mistral-5-nano"}

    @override
    async def structured_output(self, *args: Any, **kwargs: Any):
        raise NotImplementedError
        yield {}

    @override
    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.requests.append((copy.deepcopy(messages), {spec["name"]: spec for spec in tool_specs or ()}, str(system_prompt)))
        if self.refusal:
            raise self.refusal
        last = json.dumps(messages[-1])
        yield {"messageStart": {"role": "assistant"}}
        if "toolResult" in last or "Does it fold?" in last:
            yield {"contentBlockDelta": {"delta": {"text": "Yes, it does." if "Does it fold?" in last
                                                   else "The Verve+ is best, says [Trek](https://trek.com/verve)."}}}
        else:
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": "s1", "name": "search_sites"}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(
                {"query": "best e-bikes", "sites": SITES, "places": "bicycle shop in Salt Lake City"})}}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn" if "toolResult" in last or "Does it fold?" in last else "tool_use"}}
        yield {"metadata": {"usage": {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}, "metrics": {"latencyMs": 1}}}


@pytest.fixture
def websites(monkeypatch, tmp_path):
    """Crawl4AI reads PAGES in place of the web. Returns the addresses it asked for."""
    from crawl4ai import AsyncUrlSeeder
    from crawl4ai.async_crawler_strategy import AsyncHTTPCrawlerStrategy
    from crawl4ai.models import AsyncCrawlResponse
    from crawl4ai.utils import RobotsParser

    from agent.api.core import web_search

    asked: list[str] = []

    def page(url: str) -> tuple[int, str]:
        asked.append(url)
        return (200, PAGES[url]) if url in PAGES else (404, "Not here")

    async def crawl(self, url, config=None, **kwargs):
        status, html = page(url)
        return AsyncCrawlResponse(html=html, response_headers={"content-type": "text/html"}, status_code=status)

    async def send(self, request):
        status, html = page(str(request.url))
        return httpx.Response(status, html=html, request=request)

    async def public(url):
        if "127.0.0.1" in url or not url.startswith("https://"):
            raise web_search.NonRetryableSourceError("Source must resolve exclusively to public addresses")
        return "", ""

    async def can_fetch(self, url, user_agent="*"):
        assert user_agent == "Oubli"
        return "closed.example" not in url

    monkeypatch.setenv("CRAWL4_AI_BASE_DIRECTORY", str(tmp_path))
    async def uncached(self, kind, url):
        return None

    monkeypatch.setattr(AsyncUrlSeeder, "_cache_get", uncached)
    monkeypatch.setattr(AsyncHTTPCrawlerStrategy, "crawl", crawl)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", send)
    monkeypatch.setattr(web_search, "public_address", public)
    monkeypatch.setattr(RobotsParser, "can_fetch", can_fetch)
    return asked


@pytest.fixture
def nano(monkeypatch, tmp_path, websites):
    """The search on Mistral 5 Nano, with the websites and OpenStreetMap answered here."""
    from agent.api.core import web_search

    model = Nano()
    monkeypatch.setattr(sa, "build_model", lambda *args, **kwargs: model)
    for module in (sa.app_config, sa, search_ep):
        monkeypatch.setattr(module, "RON_SEARCH_PROVIDER", "mistral")
        monkeypatch.setattr(module, "RON_SEARCH_AGENT_MODEL", "mistral-5-nano")
        monkeypatch.setattr(module, "RON_SEARCH_SHOPPING_MODEL", "mistral-5-nano")
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
    monkeypatch.setattr(sa.app_config, "SEARCH_SESSIONS_DIR", tmp_path)
    monkeypatch.setattr(sa, "agent_memory", lambda *_: ())
    saved: list[tuple[str, bool]] = []

    async def save(items, *, news):
        saved.extend((item.url, news) for item in items)

    async def urls(self, site, config):
        return {
            "trek.com": [head("https://trek.com/verve", "Verve+", description="The bike.", **{"og:image": "https://trek.com/verve.jpg"}),
                         head("https://bikes.example/guide", "The guide again")],
            "news.example": [head("https://news.example/ebikes", "E-bike rules change", description="New rules.",
                                  **{"article:published_time": "2026-12-20"})],
        }[site]

    async def request(method, url, headers, body, params):
        if url == web_search.SEMANTIC_SCHOLAR_SEARCH_URL:
            raise web_search.WebSearchError("rate_limited", "Too Many Requests", status=429)
        assert (url, headers) == (web_search.NOMINATIM_SEARCH_URL, {"User-Agent": "Oubli"})
        assert params["q"] == "bicycle shop in Salt Lake City"
        return [{"osm_type": "node", "osm_id": 7, "name": "Trek Salt Lake City", "display_name": "1 Main St", "lat": "40.7", "lon": "-111.9",
                 "type": "bicycle", "extratags": {"website": "https://trek.com/slc", "phone": "+1 801 555 0100"}}]

    monkeypatch.setattr(sa, "save_pages", save)
    monkeypatch.setattr(web_search, "_request", request)
    monkeypatch.setattr(web_search, "_places", {})
    monkeypatch.setenv("HOME", str(tmp_path))
    sa.clear_search_sessions()
    model.saved = saved  # type: ignore[attr-defined]
    yield model
    sa.clear_search_sessions()


def search_on(*bodies: dict) -> list[dict[str, list[dict]]]:
    async def scenario():
        found = []
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())), base_url="http://test") as http:
            for body in bodies:
                by_name: dict[str, list[dict]] = {}
                for name, data in parse_sse((await http.post("/search/stream", json=body)).text):
                    by_name.setdefault(name, []).append(data)
                found.append(by_name)
        return found

    return asyncio.run(scenario())


def test_a_search_is_two_requests_to_nano_and_crawl4ai_fills_the_page(nano, quickwit):
    first, follow = search_on(
        {"q": "best e-bikes", "level": "medium", "session_id": "s", "location": {"location": "Salt Lake City"}},
        {"q": "Does it fold?", "level": "medium", "session_id": "s", "follow_up": True},
    )
    assert "source_error" not in first and "source_error" not in follow
    assert len(nano.requests) == 3, "two for the search, one for the follow-up"
    assert first["agent.done"][0]["model"] == "mistral/mistral-5-nano"
    assert first["agent.done"][0]["usage"] == {"input_tokens": 20, "output_tokens": 10, "total_tokens": 30}
    assert "".join(e["text"] for e in first["agent.delta"]) == "The Verve+ is best, says [Trek](https://trek.com/verve)."
    assert [step["name"] for step in first["agent.tool_use"]] == ["search_sites"]
    # The engine's sections come at once, and again with what Crawl4AI found. Brave is never asked.
    sections: dict[str, list[list[str]]] = {}
    for section in first["section"]:
        if section["status"] == "ok":
            sections.setdefault(section["kind"], []).append([item["title"] for item in section["items"]])
    assert sections == {
        "web": [["Trek", "E-bike guide"], ["Trek", "E-bike guide", "Verve+"]],
        "news": [["E-bikes on the Beltline"], ["E-bike rules change", "E-bikes, the latest", "E-bikes on the Beltline"]],
        "scholarly": [[SCHOLARLY_HIT["title"]]], "entertainment": [[ENTERTAINMENT_HIT["title"]]],
        "images": [["Verve+"]], "places": [["Trek Salt Lake City"]],
    }
    last = {section["kind"]: section for section in first["section"]}
    assert last["videos"]["status"] == "error", "no video website was named"
    assert last["images"]["items"][0]["image"] == {"url": "https://trek.com/verve.jpg"}
    place = last["places"]["items"][0]
    assert (place["url"], place["place"]["address"], place["place"]["latitude"]) == ("https://trek.com/slc", "1 Main St", 40.7)
    assert sorted(nano.saved) == [
        ("https://news.example/e-bikes", True), ("https://news.example/rules", True), ("https://trek.com/verve", False)], "only pages and stories"

    (messages, tools, prompt), (answering, _, _), _ = nano.requests
    assert "https://bikes.example/guide" in json.dumps(messages), "it is told what the engine has"
    assert {"search_sites", "web_search", "shopping", "subagent"} <= tools.keys()
    assert not any(name.startswith(("brave", "quickwit")) for name in tools) and "Salt Lake City" in prompt
    result = json.dumps(answering[-1])
    assert "The bike." in result and "https://news.example/rules" in result, "whole, not set aside to be fetched by a request more"

    # The follow-up is the same conversation, answered as text alone.
    assert follow["agent.delta"] == [{"text": "Yes, it does."}] and "section" not in follow
    assert len(nano.requests[2][0]) > len(answering)


def test_only_the_links_about_the_search_are_followed_and_closed_addresses_are_not_read(monkeypatch, websites):
    from agent.api.core import web_search

    links = ["https://trek.com/boot-a", "https://trek.com/boot-gone", "https://closed.example/boot-a", "https://127.0.0.1/boot-a"]
    monkeypatch.setitem(PAGES, "https://trek.com/boots", "<html><head><title>Wide boots</title></head><body>" + "".join(
        f'<a href="{link}">All the wide boots</a>' for link in links) + '<a href="/boots/cart">Cart</a></body></html>')
    monkeypatch.setitem(PAGES, "https://trek.com/boot-a", "<html><head><title>Boot A</title></head></html>")
    sites = [web_search.SitePage(section="web", address=address)
             for address in ("https://trek.com/boots", "https://closed.example/boots", "https://127.0.0.1/boots", "https://trek.com/missing")]
    found = asyncio.run(web_search._site_pages("wide boots", sites))
    assert {section: [(item.title, item.url) for item in items] for section, items in found.items()} == {
        "web": [("Wide boots", "https://trek.com/boots"), ("Boot A", "https://trek.com/boot-a")]}
    assert set(websites) == {"https://trek.com/boots", "https://trek.com/missing",
                             "https://trek.com/boot-a", "https://trek.com/boot-gone"}


def test_the_pages_a_search_finds_are_saved_for_the_next_one(monkeypatch, quickwit):
    from agent.api.core import provider_clients, web_search

    async def extract(url):
        if url == "https://paywalled.example/":
            raise ValueError("This publisher requires a subscription to read the full article.")
        return {"title": "Verve+ | Trek", "text": "The whole page."}

    sent: list[httpx.Request] = []
    engine = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: sent.append(request) or httpx.Response(200, json={})))
    monkeypatch.setattr(web_search, "extract_article", extract)
    monkeypatch.setattr(provider_clients, "shared_http_client", lambda: engine)
    found = [bs.DiscoverItem(kind="web", id=url, title="Verve+", url=url, description="The bike.")
             for url in ("https://www.trek.com/verve", "https://paywalled.example/", PAGE_HIT["url"])]
    asyncio.run(web_search.save_pages(found, news=False))
    assert quickwit == [("http://quickwit:7280/api/v1/_elastic/web*/_search",
                         {"query": {"terms": {"url": [item.url for item in found]}}, "size": 3})]
    (request,) = sent
    assert str(request.url) == "http://quickwit:7280/api/v1/web/ingest"
    (page,) = map(json.loads, request.content.splitlines())
    assert page.pop("crawled") and page == {"url": "https://www.trek.com/verve", "site": "trek.com", "title": "Verve+ | Trek",
                                            "summary": "The bike.", "text": "The whole page.", "news": False}


class Researcher(Nano):
    """Answers at once, as the research agent's model."""

    @override
    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.requests.append((copy.deepcopy(messages), {spec["name"]: spec for spec in tool_specs or ()}, str(system_prompt)))
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockDelta": {"delta": {"text": "The Verve+ is best (https://trek.com/verve)."}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn"}}


def test_every_agents_research_agent_is_strands_subagent_on_nano_with_crawl4ai(nano, monkeypatch):
    from fastmcp import Client

    from agent.api.core import panel_agent, web_tools

    model, built = Researcher(), list[tuple[str, str]]()
    monkeypatch.setattr(panel_agent, "build_model", lambda provider, name, **kwargs: built.append((provider, name)) or model)
    monkeypatch.setattr(web_tools, "hosted_web_clients", lambda *, wait: [])
    web_tools.research_agent.cache_clear()
    research = web_tools.research_agent()
    streamed: list[object] = []

    async def answer(task: str, effort: str) -> object:
        """Strands' subagent streams the child's events as tool stream events; the last event is the tool's result."""
        use = {"toolUseId": task, "name": "research_agent", "input": {"task": task, "agent_type": effort}}
        values = [value async for value in research.stream(use, {})]
        streamed.extend(values[:-1])
        return values[-1]

    async def run():
        async with Client(web_tools.search_mcp) as client:
            (listed,) = await client.list_tools()
            by_mcp = await client.call_tool("research_agent", {"task": "best e-bikes?", "agent_type": "high"})
        return listed, by_mcp.data, await asyncio.gather(answer("best e-bikes?", "fast"), answer("e-bike rules in Utah?", "max"))

    listed, by_mcp, results = asyncio.run(run())
    for found in [*(json.dumps(result["tool_result"]) for result in results), by_mcp]:
        assert "The Verve+ is best (https://trek.com/verve)." in found
    assert any("tool_stream_event" in event for event in streamed), "its events stream out while it searches"
    assert built == [("mistral", "mistral-5-nano")] * 3
    assert all(set(tools) == {"web_search"} for _, tools, _ in model.requests)
    assert [next(level for level in web_tools.SEARCH_EFFORTS if f"Search effort: {level}. " in prompt)
            for _, _, prompt in model.requests] == ["high", "fast", "max"]
    # The ElevenLabs agents get the same one over MCP.
    assert listed.name == "research_agent" and listed.inputSchema["required"] == ["task"]
    assert listed.inputSchema["properties"]["agent_type"]["enum"] == list(web_tools.SEARCH_EFFORTS)


def test_a_refused_search_says_why_on_every_section_it_fills(nano, quickwit):
    nano.refusal = RuntimeError("Your team has no credits")
    (events,) = search_on({"q": "best e-bikes"})
    assert "no credits" in events["source_error"][0]["message"]
    sections = {s["kind"]: s for s in events["section"]}
    empty = {"images", "videos", "places"}
    assert {k for k, s in sections.items() if s["status"] == "error"} == empty
    assert all("no credits" in sections[kind]["error"]["message"] for kind in empty)
    assert [item["title"] for item in sections["news"]["items"]] == ["E-bikes on the Beltline"], "the engine's stay"
