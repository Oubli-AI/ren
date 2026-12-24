"""Offline tests for the browser search fan-out (Brave + the Strands search agent).

Brave fixtures mirror test_discover.py.
"""
import asyncio
import json

import httpx
import pytest
from fastapi import FastAPI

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
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", None)
    monkeypatch.setattr(sa.app_config, "QUICKWIT_URL", "")
    # Search on a provider without its own search tools; the xAI tests set RON_SEARCH_PROVIDER back.
    for module in (sa.app_config, sa, search_ep):
        monkeypatch.setattr(module, "RON_SEARCH_PROVIDER", "mistral")
        monkeypatch.setattr(module, "RON_SEARCH_AGENT_MODEL", "mistral-5-flash")
        monkeypatch.setattr(module, "RON_SEARCH_SHOPPING_MODEL", "mistral-5-flash")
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
    assert request["provider"] == "mistral" and request["effort"] is None
    assert request["stream"] is True and request["input"] == "best ebikes"
    assert "tools" not in request


def test_shopping_request_unrestricted_online_and_local_by_default():
    request = sa.build_shopping_request("ebike")
    assert "preset" not in request
    assert request["model"] == sa.RON_SEARCH_SHOPPING_MODEL
    assert request["provider"] == "mistral"
    # Unrestricted by default so both online retailers and brick-and-mortar stores are returned.
    assert request["domains"] == []
    # Explicit domain list is still carried when passed.
    assert sa.build_shopping_request("ebike", domains=["amazon.com", "rei.com"])["domains"] == ["amazon.com", "rei.com"]


def test_native_strands_harness_configs_and_progressive_efforts(monkeypatch, tmp_path):
    from strands.models.openai_responses import OpenAIResponsesModel

    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test-key")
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
        assert type(agent.model) is OpenAIResponsesModel
        assert agent.model.config["model_id"] == "mistral-5-flash"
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
    assert type(shop_agent.model) is OpenAIResponsesModel
    assert shop_agent.model.config["model_id"] == "mistral-5-flash"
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
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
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
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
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
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", None)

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
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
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
    assert body["provider"] == "mistral"
    assert body["levels"] == list(sa.SEARCH_LEVELS)
    assert body["reasoning_efforts"] == dict(sa.LEVEL_REASONING_EFFORT)
    assert body["models"] == {"agent": sa.RON_SEARCH_AGENT_MODEL, "shopping": sa.RON_SEARCH_SHOPPING_MODEL}
    assert body["shopping_domains"] == []


def test_new_search_is_brave_answers_plus_glm_shopping_and_follow_up_is_the_glm_agent(monkeypatch):
    from strands.types._events import ToolStreamEvent

    from agent.api.core import brave_answers_tool

    asked: list[dict] = []
    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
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
    assert by_initial["meta"][0]["provider"] == "mistral"
    assert len(by_initial["section"]) == 7 and "source_error" not in by_initial
    # The answer is the Brave Answers stream itself: the documented body, its text and its citation.
    assert asked[0]["messages"] == [{"role": "user", "content": "breville bambino plus"}] and asked[0]["stream"] is True
    assert "".join(e["text"] for e in by_initial["agent.delta"]) == "The Bambino Plus heats in 3 seconds."
    assert by_initial["agent.citation"] == [{"url": "https://www.breville.com/bes500", "title": "breville.com"}]
    assert by_initial["agent.sources"][0]["results"][0]["snippet"] == "ThermoJet heating"
    assert by_initial["agent.done"][0]["model"] == "brave/brave"
    # Shopping is the default shopping agent, run directly.
    assert built and built[0]["provider"] == "mistral" and built[0]["model_id"] == "mistral-5-flash"
    assert by_initial["shopping.done"][0]["model"] == "mistral/mistral-5-flash"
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
    assert by_follow["agent.done"][0]["model"] == "mistral/mistral-5-flash" and by_follow["agent.done"][0]["effort"] is None
    # Its shopping subagent still streams into the shopping lane.
    assert by_follow["shopping.delta"] and by_follow["shopping.done"][0]["model"] == "mistral/mistral-5-flash"


def test_a_failing_answer_lane_does_not_stop_shopping(monkeypatch):
    from agent.api.core import brave_answers_tool

    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": {"code": "RATE_LIMITED", "detail": "slow down"}})

    monkeypatch.setattr(sa.app_config, "MISTRAL_API_KEY", "mistral-test")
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


# --- Search on xAI: grok-4.7 with its own tools ---------------------------------


PAGE = {
    "news": [{"title": "E-bike rules change", "url": "https://news.example/ebikes", "description": "New rules.",
              "published": "2026-12-20"}],
    "images": [{"title": "Verve+ in blue", "image_url": "https://trek.com/verve.jpg", "page_url": "https://trek.com/verve"}],
    "videos": [{"title": "Verve+ review", "url": "https://youtube.com/watch?v=1", "description": "A review.", "duration": "8:01"}],
    "places": [{"name": "Trek Salt Lake City", "url": "https://trek.com/slc", "address": "1 Main St", "rating": 4.8}],
    "web": [{"title": "Verve+", "url": "https://trek.com/verve", "description": "The bike."},
            {"title": "The guide again", "url": "https://bikes.example/guide", "description": "The engine has it."}],
    "scholarly": [{"title": "Riding uphill", "url": "https://doi.org/10.1/y", "description": "Hills.", "authors": ["C. Hill"]}],
    "entertainment": [{"title": "Premium Rush", "url": "https://en.wikipedia.org/wiki/Premium_Rush", "description": "A chase.",
                       "type": "film"}],
}


@pytest.fixture
def grok(monkeypatch, tmp_path):
    """xAI's chat service on localhost, so ``xai_sdk`` and ``strands_xai`` run as they are; yields the requests it got."""
    import functools
    from contextlib import asynccontextmanager

    import grpc
    import strands_xai.xai
    from xai_sdk import AsyncClient
    from xai_sdk.proto import chat_pb2, chat_pb2_grpc, usage_pb2

    # The web tab's model, Mistral 5 Nano, is answered by the same service, under its own name.
    build = sa.build_model
    monkeypatch.setattr(sa, "build_model", lambda provider, model, *args, **kwargs: build(
        "xai", model, *args, **({**kwargs, "hosted_tools": False} if provider == "mistral" else kwargs)))
    for module in (sa.app_config, sa, search_ep):
        monkeypatch.setattr(module, "RON_SEARCH_PROVIDER", "xai")
        monkeypatch.setattr(module, "RON_SEARCH_AGENT_MODEL", "grok-4.7")
        monkeypatch.setattr(module, "RON_SEARCH_SHOPPING_MODEL", "grok-4.7")
    monkeypatch.setattr(sa.app_config, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(sa.app_config, "SEARCH_SESSIONS_DIR", tmp_path)
    monkeypatch.setattr(sa, "agent_memory", lambda *_: ())
    saved: list[tuple[str, bool]] = []

    async def save(items, *, news):
        saved.extend((item.url, news) for item in items)

    monkeypatch.setattr(sa, "save_pages", save)
    sa.clear_search_sessions()
    requests: list = []
    tabs = {tab.__name__: kind for kind, tab in sa.TABS.items()}

    def call(id_: str, name: str, arguments: dict, kind) -> dict:
        return {"tool_calls": [{"id": id_, "type": kind, "function": {"name": name, "arguments": json.dumps(arguments)}}]}

    class Grok(chat_pb2_grpc.ChatServicer):
        refuse = False

        async def GetCompletionChunk(self, request, context):
            requests.append(request)
            if self.refuse:
                await context.abort(grpc.StatusCode.PERMISSION_DENIED, "Your team has no credits")
            tab = next((t.function.name for t in request.tools if t.function.name in tabs), None)
            follow_up = "Does it fold?" in str(request.messages[-1])
            deltas = [
                {"content": "Filling the tab."},
                call("s3", "web_search", {"query": "e-bikes web", "sites": []}, chat_pb2.TOOL_CALL_TYPE_CLIENT_SIDE_TOOL),
            ] if tab == "WebTab" and all(m.role != chat_pb2.ROLE_TOOL for m in request.messages) else [
                call("s3", "web_search", {"query": f"e-bikes {tabs[tab]}"}, chat_pb2.TOOL_CALL_TYPE_WEB_SEARCH_TOOL),
                call("c1", tab, {"results": PAGE[tabs[tab]]}, chat_pb2.TOOL_CALL_TYPE_CLIENT_SIDE_TOOL),
            ] if tab else [{"content": "Yes, it does."}] if follow_up else [
                {"reasoning_content": "Look it up."},
                call("s1", "web_search", {"query": "best e-bikes"}, chat_pb2.TOOL_CALL_TYPE_WEB_SEARCH_TOOL),
                call("s2", "x_keyword_search", {"query": "e-bikes"}, chat_pb2.TOOL_CALL_TYPE_X_SEARCH_TOOL),
                {"content": "The Verve+ is best.[[1]](https://trek.com/verve)",
                 "citations": [{"id": "1", "web_citation": {"url": "https://trek.com/verve"}}]},
            ]
            for delta in deltas:
                yield chat_pb2.GetChatCompletionChunk(
                    id="r", model="grok-4.7",
                    outputs=[{"index": 0, "delta": {"role": chat_pb2.ROLE_ASSISTANT, **delta}}],
                    usage=usage_pb2.SamplingUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15))

    servicer = Grok()

    @asynccontextmanager
    async def serve():
        server = grpc.aio.server()
        chat_pb2_grpc.add_ChatServicer_to_server(servicer, server)
        port = server.add_insecure_port("localhost:0")
        await server.start()
        monkeypatch.setattr(strands_xai.xai, "AsyncClient",
                            functools.partial(AsyncClient, api_host=f"localhost:{port}", use_insecure_channel=True))
        try:
            yield
        finally:
            await server.stop(None)

    serve.requests, serve.servicer, serve.saved = requests, servicer, saved  # type: ignore[attr-defined]
    yield serve
    sa.clear_search_sessions()


def tabs_of(request) -> set[str]:
    """The tab schemas a request to Grok carries."""
    return {t.function.name for t in request.tools} & sa.TAB_NAMES


def search_on(serve, *bodies: dict) -> list[dict[str, list[dict]]]:
    async def scenario():
        found = []
        async with serve(), httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with(brave_client())),
                                              base_url="http://test") as http:
            for body in bodies:
                by_name: dict[str, list[dict]] = {}
                for name, data in parse_sse((await http.post("/search/stream", json=body)).text):
                    by_name.setdefault(name, []).append(data)
                found.append(by_name)
        return found

    return asyncio.run(scenario())


def test_grok_runs_the_search_with_its_own_tools_and_fills_the_tabs(grok, quickwit):
    first, follow = search_on(
        grok,
        {"q": "best e-bikes", "level": "medium", "session_id": "s", "location": {"location": "Salt Lake City"}},
        {"q": "Does it fold?", "level": "medium", "session_id": "s", "follow_up": True},
    )
    assert "source_error" not in first and "source_error" not in follow
    assert first["agent.done"][0]["model"] == "xai/grok-4.7"
    # The answer is Grok's text; its tool calls are steps in the chain of thought, never text.
    assert "".join(e["text"] for e in first["agent.delta"]) == "The Verve+ is best.[[1]](https://trek.com/verve)"
    steps = [(s["name"], (s["input"] if isinstance(s["input"], dict) else json.loads(s["input"]))["query"])
             for s in first["agent.tool_use"]]
    assert steps[:2] == [("web_search", "best e-bikes"), ("x_keyword_search", "e-bikes")]
    assert sorted(set(steps[2:])) == sorted(("web_search", f"e-bikes {kind}") for kind in sa.TABS), "a search for every thin tab"
    assert first["agent.done"][0]["usage"] == {"input_tokens": 90, "output_tokens": 45, "total_tokens": 135}
    assert first["agent.citation"] == [{"url": "https://trek.com/verve", "title": "trek.com"}]
    # Quickwit fills its tabs at once; each comes again with what Grok found for it. Brave is never asked.
    sections: dict[str, list[list[str]]] = {}
    for section in first["section"]:
        sections.setdefault(section["kind"], []).append([item["title"] for item in section["items"]])
    assert sections == {
        "web": [["Trek", "E-bike guide"], ["Trek", "E-bike guide", "Verve+"]],
        "news": [["E-bikes on the Beltline"], ["E-bike rules change", "E-bikes on the Beltline"]],
        "scholarly": [[SCHOLARLY_HIT["title"]], [SCHOLARLY_HIT["title"], "Riding uphill"]],
        "entertainment": [[ENTERTAINMENT_HIT["title"]], [ENTERTAINMENT_HIT["title"], "Premium Rush"]],
        "images": [["Verve+ in blue"]], "videos": [["Verve+ review"]], "places": [["Trek Salt Lake City"]],
    }
    last = {section["kind"]: section["items"] for section in first["section"]}
    assert last["images"][0]["image"] == {"url": "https://trek.com/verve.jpg"}
    assert last["places"][0]["place"]["address"] == "1 Main St"
    assert (last["scholarly"][1]["author"], last["entertainment"][1]["work"]) == ("C. Hill", {"type": "film"})
    assert first["shopping.done"]
    asked = {tab: str(r.messages) for r in grok.requests for tab in tabs_of(r)}
    assert "at least 48 web results" in asked["WebTab"] and "https://bikes.example/guide" in asked["WebTab"]
    assert "at least 50 images results" in asked["ImagesTab"]
    assert sorted(grok.saved) == [("https://news.example/ebikes", True), ("https://trek.com/verve", False)], "only pages and stories"

    request, later = [r for r in grok.requests if not tabs_of(r)]
    assert {r.model for r in grok.requests if "WebTab" in tabs_of(r)} == {"mistral-5-nano"}, "the web tab is Mistral 5 Nano's"
    assert {r.model for r in grok.requests if "WebTab" not in tabs_of(r)} == {"grok-4.7"}
    hosted = {t.WhichOneof("tool") for t in request.tools} - {"function"}
    web = next(t.web_search for t in request.tools if t.HasField("web_search"))
    assert web.enable_image_search and web.enable_image_understanding and not web.allowed_domains and not web.excluded_domains
    assert (web.user_location.country, web.user_location.city) == ("US", "Salt Lake City")
    assert hosted == {"web_search", "x_search", "code_execution", "image_generation"}
    names = {t.function.name for t in request.tools if t.HasField("function")}
    assert {"subagent", "shopping"} <= names
    assert "web_search" not in names and not any(n.startswith(("brave", "quickwit")) for n in names)
    assert "Salt Lake City" in request.messages[0].content[0].text

    # The follow-up is the same conversation, answered as text alone.
    assert follow["agent.delta"] == [{"text": "Yes, it does."}] and "section" not in follow
    assert len(later.messages) > len(request.messages)


def test_a_full_tab_is_not_searched_again(grok, quickwit, monkeypatch):
    monkeypatch.setattr(sa, "TAB_RESULTS", 1)
    (events,) = search_on(grok, {"q": "best e-bikes"})
    assert {tab for r in grok.requests for tab in tabs_of(r)} == {"ImagesTab", "PlacesTab", "VideosTab"}
    assert sorted(s["kind"] for s in events["section"]) == sorted(sa.TABS)


def test_a_tab_reads_the_sites_own_lists_of_pages_until_it_has_enough(monkeypatch):
    from crawl4ai import AsyncUrlSeeder

    from agent.api.core import web_search

    asked: list[tuple[str, str, str]] = []

    async def urls(self, site, config):
        asked.append((site, config.source, config.pattern))
        if site == "broken.example":
            raise RuntimeError("Invalid input ConnectionInputs.SEND_SETTINGS in state ConnectionState.CLOSED")
        if site == "endless.example":
            await asyncio.Event().wait()
        return [{"url": f"https://{site}/wide-boots", "status": "valid", "head_data": {
                    "title": "Wide boots", "meta": {"description": "For wide feet.", "og:image": "https://trek.com/b.jpg"}}},
                {"url": f"https://{site}/gone", "status": "not_valid", "head_data": {}}]

    monkeypatch.setattr(AsyncUrlSeeder, "urls", urls)
    monkeypatch.setattr(web_search, "TAB_RESULTS", 1)
    sites = [web_search.SiteSearch(site=site, words="wide*boot") for site in ("broken.example", "trek.com", "endless.example")]
    assert asyncio.run(web_search.search_sites(query="wide boots", sites=sites)) == [
        {"url": "https://trek.com/wide-boots", "title": "Wide boots", "description": "For wide feet.",
         "image": "https://trek.com/b.jpg", "published": None}]
    assert asked == [(site.site, "sitemap", "*wide*boot*") for site in sites]


def test_a_site_on_a_private_network_is_not_read(tmp_path, monkeypatch):
    from agent.api.core import web_search

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CRAWL4_AI_BASE_DIRECTORY", str(tmp_path))
    sent: list[httpx.Request] = []
    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client(
        **kwargs | {"transport": httpx.MockTransport(lambda request: sent.append(request) or httpx.Response(200))}))
    assert asyncio.run(web_search.search_sites(query="x", sites=[web_search.SiteSearch(site="127.0.0.1", words="x")])) == []
    assert sent == []


def test_the_pages_grok_finds_are_saved_for_the_next_search(monkeypatch, quickwit):
    from agent.api.core import provider_clients, web_search

    async def extract(url):
        if url == "https://paywalled.example/":
            raise ValueError("This publisher requires a subscription to read the full article.")
        return {"title": "Verve+ | Trek", "text": "The whole page."}

    sent: list[httpx.Request] = []
    engine = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: sent.append(request) or httpx.Response(200, json={})))
    monkeypatch.setattr(web_search, "extract_article", extract)
    monkeypatch.setattr(provider_clients, "shared_http_client", lambda: engine)
    found = [sa.WebResult(title="Verve+", url=url, description="The bike.").item()
             for url in ("https://www.trek.com/verve", "https://paywalled.example/", PAGE_HIT["url"])]
    asyncio.run(web_search.save_pages(found, news=False))
    assert quickwit == [("http://quickwit:7280/api/v1/_elastic/web*/_search",
                         {"query": {"terms": {"url": [item.url for item in found]}}, "size": 3})]
    (request,) = sent
    assert str(request.url) == "http://quickwit:7280/api/v1/web/ingest"
    (page,) = map(json.loads, request.content.splitlines())
    assert page.pop("crawled") and page == {"url": "https://www.trek.com/verve", "site": "trek.com", "title": "Verve+ | Trek",
                                            "summary": "The bike.", "text": "The whole page.", "news": False}


def test_every_agents_research_agent_is_strands_subagent_on_grok_with_xais_own_tools(grok):
    from agent.api.core import web_tools

    web_tools._presets.cache_clear()
    web_tools.research_agent.cache_clear()
    research = web_tools.research_agent()
    streamed: list[object] = []

    async def answer(task: str, effort: str) -> object:
        """Strands' subagent streams the child's events as tool stream events; the last event is the tool's result."""
        use = {"toolUseId": task, "name": "research_agent", "input": {"task": task, "agent_type": effort}}
        values = [value async for value in research.stream(use, {})]
        streamed.extend(values[:-1])
        return values[-1]

    async def two_at_once():
        async with grok():
            return await asyncio.gather(answer("best e-bikes?", "fast"), answer("e-bike rules in Utah?", "max"),
                                        web_tools.research_for_mcp("e-bikes for the ElevenLabs agents?", "medium"))

    try:
        *results, by_mcp = asyncio.run(two_at_once())
    finally:
        web_tools._presets.cache_clear()
        web_tools.research_agent.cache_clear()
    for found in [*(json.dumps(result["tool_result"]) for result in results), by_mcp]:
        assert "The Verve+ is best.[[1]](https://trek.com/verve)" in found
    # The research agent's own events stream out while it searches.
    assert any("tool_stream_event" in event for event in streamed)
    assert len(grok.requests) == 3
    for request in grok.requests:
        assert request.model == "grok-4.7"
        assert {t.WhichOneof("tool") for t in request.tools} == {"web_search", "x_search", "code_execution", "image_generation"}
        assert not any(t.HasField("function") for t in request.tools), "Grok's own tools only"
    from xai_sdk.proto import chat_pb2

    assert sorted(chat_pb2.ReasoningEffort.Name(request.reasoning_effort) for request in grok.requests) == [
        "EFFORT_LOW", "EFFORT_MEDIUM", "EFFORT_XHIGH"], "fast, medium and max"


def test_the_elevenlabs_agents_get_the_same_research_agent_over_mcp(grok):
    from fastmcp import Client

    from agent.api.core import web_tools

    web_tools._presets.cache_clear()

    async def run():
        async with grok(), Client(web_tools.search_mcp) as client:
            return await client.list_tools(), await client.call_tool("research_agent", {"task": "best e-bikes?", "agent_type": "high"})

    try:
        (listed,), answer = asyncio.run(run())
    finally:
        web_tools._presets.cache_clear()
    assert listed.name == "research_agent" and listed.inputSchema["required"] == ["task"]
    assert listed.inputSchema["properties"]["agent_type"]["enum"] == list(web_tools.SEARCH_EFFORTS)
    assert "The Verve+ is best.[[1]](https://trek.com/verve)" in answer.data


def test_a_refused_grok_search_says_why_on_every_tab_it_fills(grok, quickwit):
    grok.servicer.refuse = True
    (events,) = search_on(grok, {"q": "best e-bikes"})
    assert "no credits" in events["source_error"][0]["message"]
    sections = {s["kind"]: s for s in events["section"]}
    engine = {"web", "news", "scholarly", "entertainment"}
    assert {k for k, s in sections.items() if s["status"] == "error"} == PAGE.keys() - engine
    assert all("no credits" in sections[kind]["error"]["message"] for kind in PAGE.keys() - engine)
    assert [item["title"] for item in sections["news"]["items"]] == ["E-bikes on the Beltline"], "the engine's stay"
