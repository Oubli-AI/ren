# Browser Search — contract

One query from the navigation-accordion search bar becomes `ron://search?q=<query>&level=<level>`
(the tab URL is the source of truth) and the results page streams everything below from
`POST /search/stream` (`agent/api/endpoints/search.py`, Strands Harness Search Agent and
Shopping Subagent in `agent/api/core/search_agent.py`).

## Sources per search

On Mistral (the default `RON_SEARCH_PROVIDER`; owner, 2026-12-24: "We want Crawl for AI. to be the search engine with Mistral
5 Nano") a search is two requests to Mistral 5 Nano (`mistral/mistral-5-nano`):

1. Quickwit fills `web`, `news`, `entertainment` and, with Semantic Scholar, `scholarly` at once, a result being a document with
   every word of the query in one field. The Search agent is given what it found (`web_search.found_text`) and names websites'
   own pages for every section, and one kind of place, in one call of `search_sites`.
2. `search_sites` streams what it found to the page, section by section, with no request to a model, and returns it to the
   agent, which writes the answer.

The first request of a new search has to call `search_sites`: `_search_first`, Strands' model middleware
(strandsagents.com/docs/user-guide/sdk/agents/middleware), sets its `tool_choice`, which Mistral's Responses API takes with a
function's name (docs.mistral.ai/api/endpoint/responses). Left to choose, Nano answered from the user's memory (Tim,
2026-12-25: "The search agent isn't pulling anything in"). A shopping search so takes a request more, as `shopping` is called
after it. The answer and the follow-ups are the model's own choice.

`search_sites` (`core/web_search.py`) reads the pages with Crawl4AI: `arun_many` over its HTTP strategy with
`check_robots_txt=True` (docs.crawl4ai.com/api/arun_many), then the heads of the pages they link to whose link holds a word of
the query, with `AsyncUrlSeeder.extract_head_for_urls` (docs.crawl4ai.com/core/url-seeding). Ours: a website has 10 seconds to
send its page (`PAGE_SECONDS`), and one page adds at most 10 links (`SITE_PAGES`). Every address must be public, and the linked
pages' robots.txt is checked with Crawl4AI's `RobotsParser` in an httpx request hook, as the seeder doesn't check it. Oubli
names itself `Oubli`. Crawl4AI's own server has no tool for this (0.9.7, tried 2026-12-25): its `crawl` tool returns whole raw
pages, and with its link previews on (`link_preview_config`) the server waits for its own proxy until each times out, 5 seconds a
page in which it answers nothing else. So this is a tool of ours, a Strands `@tool` async generator
(strandsagents.com, tools, custom tools), on Crawl4AI's Python SDK. It doesn't list whole websites by their sitemaps: some have tens of thousands of them, which Crawl4AI asks
for at once. `images` are the found pages' own pictures (`og:image`). `places` come from OpenStreetMap's Nominatim, one request a
second for the whole app and its answers kept, as its policy asks (operations.osmfoundation.org/policies/nominatim).
Search engines' result pages are not read: their robots.txt or terms forbid it (checked 2026-12-25: Google, Bing, Brave, Yahoo,
DuckDuckGo, YouTube). The agent asks Nano again only when it calls another of its tools: `crawl4ai_md` (Crawl4AI's own page
reader, over its MCP server), `shopping`, `web_fetch`.
`crawl4ai_md` checks robots.txt on every page too: Crawl4AI's server-wide default, `CrawlerRunConfig.set_defaults`, turns it on
as its server starts (ren-mobile's `deploy/vm/crawl4ai/robots.py`; docs.crawl4ai.com/core/browser-crawler-config).
Crawl4AI's check, in both places, lets a page through when the website doesn't hand over its robots.txt within 2 seconds: Wikipedia
refuses it to clients that don't name themselves, as Crawl4AI's request for it doesn't, so its closed pages are read (seen on
the server, 2026-12-25). Crawl4AI has no setting for that.
Its results stay in the conversation whole (`contextManager.strategies` leaves out the harness's own setting aside of long results), as fetching one back would
be a request more.

The web pages and news stories found this way are downloaded with the reader (`articles.extract_article`) after the section is
sent, and added to Quickwit's `web` index (`web_search.save_pages`, `POST /api/v1/web/ingest`; a search finds them about a minute
later). `shopping.*` streams when the agent calls its `shopping` tool. No Brave, Exa or Apify request is made. The table describes
a search on another provider (`RON_SEARCH_PROVIDER=nim`).

| Source | Detail |
|---|---|
| Brave `/web/search` | `count=20` (API page max), `result_filter=web,discussions` |
| Brave `/news/search` | `count=50` |
| Brave `/videos/search` | `count=50` |
| Brave `/images/search` | `count=50` |
| Brave `/local/place_search` | `count=20`; query plus optional profile `location` |
| Semantic Scholar `/graph/v1/paper/search` | `limit=50`, its own relevance order; the `scholarly` section opens with it, then Quickwit's papers it does not have (no key needed; without one it shares one limit with everyone keyless, `SEMANTIC_SCHOLAR_API_KEY` gives its own; when it fails the section keeps Quickwit's and carries the `error`) |
| Quickwit `sites` | The `web` section opens with the official site the query names in full, by any of its names on Wikidata (CC0), the best known when several share one |
| Quickwit `web*` (`web`, `web-2`, `web-3`) | `size=50`, BM25 over Common Crawl's pages (Atlantic-CC, English); `news` is `size=50` over the news stories among them. Their date is the day Common Crawl saved them |
| Crawl4AI | The pages of the websites Mistral 5 Nano names, live, and the ones they link to. This product includes software developed by UncleCode (https://x.com/unclecode) as part of the Crawl4AI project (https://github.com/unclecode/crawl4ai) |
| OpenStreetMap Nominatim | `places`, up to 40 of one kind (`© OpenStreetMap contributors`, ODbL) |
| Quickwit `scholarly` | `size=50`, BM25 over OpenAlex's works (CC0): authors, year, venue, times cited, open PDF |
| Quickwit `entertainment` | `size=50`, BM25 over Wikipedia's films, television, music, books and games (CC BY-SA 4.0, credited under the list) |
| Answer: Brave Answers | The first answer to a query is Brave Answers itself (`BraveAnswersClient.stream`, `POST /chat/completions`, `BRAVE_ANSWERS_API_KEY`), forwarded as `agent.delta` / `agent.citation` / `agent.sources` / `agent.done` (`model: brave/<model>`). No Ron model is involved. |
| Strands Harness Search Agent (`nim/z-ai/glm-5.3-flash`), follow-ups | Built via the native `strands_harness` configuration system (`define_harness_agent_config` + `harness_agent_kwargs_from_config` -> `create_harness()`) from `agent/api/configs/search/{fast,low,medium,high,xhigh}.json`. Runs on the SDK `OpenAIModel` against NVIDIA NIM (GLM-5.3-Flash) with the level's effort mapped onto `low\|high\|max` (`fast: low`, `low: low`, `medium: high`, `high: high`, `xhigh: max`), Brave tools only (`brave_web_search`, `brave_news_search`, `brave_image_search`, `brave_local_search`, `brave_rich_answer`, `brave_answer`), `web_fetch`, and the `subagent` tool (`make_subagent` with the `"shopping"` preset). Persisted per `session_id` via `create_harness(session={"id": session_id, "dir": SEARCH_SESSIONS_DIR})`; it starts from the answered Brave Answers turn. |
| Strands Harness Shopping agent (`nim/z-ai/glm-5.3-flash`) | Configured in `agent/api/configs/search/shopping.json` (`create_harness()`, Brave tools only). A new search runs it directly beside the answer; a follow-up reaches it as the Search Agent's native `subagent` tool. Unrestricted across the web (`RON_SEARCH_SHOPPING_DOMAINS=[]` by default) so it finds both **Online Retailers** and **Brick-and-Mortar / Local Stores** (`brave_local_search`). Its events stream into `shopping.*`. |

Search levels correlate 1:1 with the portable Strands Harness configs under
`agent/api/configs/search/`: `fast`, `low`, `medium`, `high`, `xhigh`
(`search_agent.SEARCH_LEVELS`; default `RON_SEARCH_DEFAULT_LEVEL` = `low`).
The level selector lives in the navigation accordion's search bar and persists in the
search store (`ron-search` localStorage, level only).

## HTTP surface

- `GET /search/status` → `{configured: {brave, xai, agent}, provider, levels, level_efforts, default_level, models: {agent, shopping}, shopping_domains}`.
- `POST /search/stream` — body `{q (1..400), level?, country?, location?: FeedLocation, shopping?, session_id?, follow_up?}`.
  Invalid level → 422 `{code: "invalid_level"}`; no search/agent key set → 503 `{code: "not_configured"}`.
  When `follow_up: true` and `session_id` is supplied, static Brave section fan-out is skipped and the `create_harness` Search Agent (GLM-5.3-Flash) continues the conversation from the answered turn.
  Otherwise an SSE stream framed `event: <name>\ndata: <json>\n\n`.

## SSE events

| Event | Data | Meaning |
|---|---|---|
| `meta` | `{q, level, model, provider, effort, shopping_model, country, session_id, follow_up}` | First frame; the run's provenance and session id |
| `section` | `{kind: web\|news\|videos\|images\|places\|scholarly\|entertainment, q, status, items: DiscoverItem[], error?}` | One per Brave or Quickwit call as it completes; failures are isolated per section (`error` = `error_payload`) |
| `agent.delta` / `agent.reasoning` | `{text}` | Streamed answer / reasoning text |
| `agent.citation` | `{url, title}` | Inline or markdown URL citation |
| `agent.sources` / `agent.images` / `agent.fetched` | `{results: [...]}` | Brave Answers citations (new search) or Brave tool sources and images (follow-up) |
| `agent.tool_use` / `agent.tool_result` | `{id, name, input}` / `{id, status, output}` | Each tool the Search agent calls, as Strands reports it; the answer's Chain of Thought shows its queries and results as badges, its pictures and video stills as images |
| `agent.done` | `{usage, model, incomplete}` | Terminal for the main answer turn |
| `shopping.*` | same shapes as `agent.*` (`shopping.sources` carry `kind: "online" \| "local"` plus optional `address`, `rating`, `review_count`, `price_range`, `hours`, `phone`, `distance`) | The Shopping Subagent's stream |
| `source_error` | `{source: agent\|shopping\|internal, code, message, status}` | One lane failed; the rest keep streaming |
| `done` | `{duration_ms}` | Always the last frame |

## Renderer

- `src/lib/search-api.ts` — pure SSE parser + `SearchRunState` reducer + `beginFollowUpState` + tab projections
  (`mergedWebResults` = agent sources ∪ Brave web/discussions with
  `origin: agent|brave|both`; `mergedImages` likewise). Tested by
  `src/lib/search-api.test.ts` (`node --experimental-strip-types --test`).
- `src/stores/searchResultsStore.ts` — runs the initial search stream (`start`) and multi-turn conversational follow-ups (`sendFollowUp`).
- `src/pages/SearchResultsPage.tsx` + `src/components/search/` — the tabbed results site:
  AI Agent (multi-turn conversation history + streamed answer + citations + `PromptInput` follow-up composer from `src/components/ai-elements/prompt-input.tsx`), Web (the best result in a block of its own, then
  Consensus → Agent picks → Across the web, each site with its own icon), Local (God's Eye View's own MCP App over the places' area, a street-level view of each place in the globe's drawer, and Google Maps directions to it), News,
  Images (agent + Brave masonry), Videos, Scholarly, Entertainment, Shopping (buying guide +
  Brick-and-Mortar & Local Stores section + Online Retailers grouped by merchant).
- `src/lib/search-view.ts` + `src/components/shared/SearchSteps.tsx` — reads any search tool's input and result for the Chain of Thought
  components, here and in the agent panel, the voice agent and the Squad. It also reads xAI's own tool calls
  (`serverToolStep`; `splitServerToolCalls` for the `[xAI Tool: …]` lines `strands_xai` writes into the text), the inline
  citations and the pictures in an answer.
- The steps are composed as AI Elements' own example (https://elements.ai-sdk.dev/components/chain-of-thought): `defaultOpen`,
  `ChainOfThoughtHeader`, a sentence and an icon per step, `active` for the one running, and the pictures of an answer in one
  step, side by side (each an `Image` in `ChainOfThoughtImage` with its caption; one under another on a phone). In the agent panel a model call's reasoning, searches,
  sources and pictures are one Chain of Thought above its answer (`ServerResearch`).
- Result clicks open a NEW tab via `window.electron.tabs.create(url)`.

## Electron

- `browser:search` IPC (`electron/main.ts`) navigates the active tab to
  `ron://search?q=…&level=…`; `browser:navigate` accepts the same URL directly (what
  the drawer and URL bar use). `ron://search` is an internal page (no WebContentsView),
  titled "Search".

## Env

`RON_SEARCH_PROVIDER` (default `mistral`), `RON_SEARCH_AGENT_MODEL` (default `mistral-5-nano`),
`RON_SEARCH_SHOPPING_MODEL` (default `mistral-5-nano`), `RON_SEARCH_DEFAULT_LEVEL` (default `low`),
`RON_SEARCH_SHOPPING_DOMAINS` (default `[]` — unrestricted across online and brick-and-mortar stores) — see
`agent/api/core/config.py`. `BRAVE_SEARCH_API_KEY` and `MISTRAL_API_KEY` stay
server-side; `RON_QUICKWIT_URL` is Quickwit's REST address (ren-mobile `deploy/vm/quickwit`). `/search/*` responses never carry them.

## Tests

`agent/tests/test_search.py` (offline; Strands Harness config loading, `create_harness` instantiation,
progressive reasoning efforts, shopping `subagent` tool streaming, multi-turn conversational follow-up,
and endpoint fan-out/error isolation) — `./venv/bin/python -m pytest agent/tests/test_search.py -q`.
