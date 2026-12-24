"""Oubli's search engine without Brave: the Search page's and Discover's sections, and the Search page's answer.

While ``config.brave_tools_enabled()`` is off (the default; ``RON_BRAVE_TOOLS=1`` turns Brave back on), sections come
from here instead of ``BraveClient``, in the same ``FeedSection`` / ``DiscoverItem`` shapes:

- ``videos``: Exa ``POST /search`` on YouTube and Vimeo (``includeDomains``);
- ``places``: Apify's Google Maps Scraper (``compass~crawler-google-places``) through
  ``run-sync-get-dataset-items``, without reviews, images or detail pages, its cost capped by ``maxTotalChargeUsd``;
- ``web``: the official site ``q`` names, from Quickwit's ``sites`` index (Wikidata), then its best pages of the web (Common
  Crawl); ``news``: the news stories among those pages. Whether Brave is on or off, the Search page takes both from here;
- ``scholarly``: Semantic Scholar's relevance search (``GET /graph/v1/paper/search``), then the rest of what Quickwit finds;
- ``scholarly`` and ``entertainment``: Quickwit's index of that name (OpenAlex; Wikipedia's films, television, music,
  books and games) through its Elasticsearch-compatible ``_search``, ranked by BM25, whether Brave is on or off;
- the answer: Exa ``POST /answer`` with ``stream: true``, its text deltas and then its citations.

Semantic Scholar needs no key (``SEMANTIC_SCHOLAR_API_KEY`` raises its limit). Exa and Apify are used only where their key
is set (``EXA_API_KEY``, ``APIFY_TOKEN``); a section whose provider has no key
reports ``not_configured``, as Brave's do without ``BRAVE_SEARCH_API_KEY``. ``images`` come from Brave alone and report
``not_configured`` here; Brave's ``rich`` vertical has no counterpart here.
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime
from collections.abc import AsyncIterator, Coroutine
from typing import Any, NotRequired, TypedDict

import httpx

from pydantic import BaseModel, Field
from strands import tool

from agent.api.core import config as app_config
from agent.api.core.articles import NonRetryableSourceError, extract_article, public_address
from agent.api.core.brave_search import (
    BraveClient,
    DiscoverItem,
    FeedLocation,
    FeedRequest,
    FeedSection,
    SectionRequest,
    hostname,
    run_section,
)

logger = logging.getLogger(__name__)

EXA_SEARCH_URL = "https://api.exa.ai/search"
SEMANTIC_SCHOLAR_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
SEMANTIC_SCHOLAR_FIELDS = (
    "title,url,externalIds,abstract,venue,year,publicationDate,authors,citationCount,openAccessPdf,publicationTypes,fieldsOfStudy"
)
EXA_ANSWER_URL = "https://api.exa.ai/answer"
APIFY_RUN_SYNC_URL = "https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items"
#: Exa's ``numResults`` is 1-100.
EXA_MAX_RESULTS = 100
#: What each section of the Search page holds at least (Tim, 2026-12-24): one Oubli's own engine leaves below it is filled.
TAB_RESULTS = 50
#: Our own limits, as Crawl4AI has none: the seconds a section waits for its websites, some of which list millions of pages,
#: and the pages one website may add.
SITES_SECONDS = 20
SITE_PAGES = 10
#: The web pages' indexes, searched together (quickwit.io/docs/reference/es_compatible_api#search-multiple-indices).
QUICKWIT_WEB = "web*"
#: The sections Quickwit answers, each from its index of that name (``web`` and ``news`` from ``QUICKWIT_WEB``) and these of its fields.
QUICKWIT_SECTIONS = {
    "web": ["title", "site", "text"],
    "news": ["title", "site", "text"],
    "scholarly": ["title", "abstract", "authors", "topic"],
    "entertainment": ["title", "summary", "text"],
}
#: The sections Brave has no counterpart for.
NOT_BRAVES = frozenset({"scholarly", "entertainment"})
VIDEO_DOMAINS = ("youtube.com", "vimeo.com")
APIFY_PLACE_FIELDS = (
    "title,address,totalScore,reviewsCount,phone,website,url,categoryName,categories,location,imageUrl,placeId,"
    "price,openingHours,permanentlyClosed,temporarilyClosed"
)


class WebSearchError(Exception):
    """One provider call failed; ``code`` and ``status`` follow ``BraveSearchError``'s per-source error payload."""

    def __init__(self, code: str, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


def section_provider(kind: str) -> tuple[str, str | None]:
    """The provider of a section kind and its key; ``images`` are Brave's alone."""
    if kind == "videos":
        return "Exa", app_config.EXA_API_KEY
    if kind == "places":
        return "Apify", app_config.APIFY_TOKEN
    if kind in QUICKWIT_SECTIONS:
        return "Quickwit", app_config.QUICKWIT_URL
    return "Brave", None


def configured() -> bool:
    """Any of the providers that need setting up is."""
    return bool(app_config.EXA_API_KEY or app_config.APIFY_TOKEN or app_config.QUICKWIT_URL)


async def _request(method: str, url: str, headers: dict[str, str], body: dict[str, Any] | None,
                   params: dict[str, str] | None) -> Any:
    from agent.api.core.provider_clients import shared_http_client

    try:
        response = await shared_http_client().request(method, url, headers=headers, json=body, params=params)
    except httpx.HTTPError as error:
        raise WebSearchError("upstream", f"{hostname(url)}: {error}", status=502) from error
    if response.status_code >= 400:
        code = "rate_limited" if response.status_code == 429 else "upstream"
        raise WebSearchError(code, f"{hostname(url)} answered {response.status_code}: {response.text[:300]}",
                             status=response.status_code)
    return response.json()


async def _post(url: str, headers: dict[str, str], body: dict[str, Any], params: dict[str, str] | None = None) -> Any:
    return await _request("POST", url, headers, body, params)


async def exa_videos(q: str, count: int, country: str) -> list[DiscoverItem]:
    body = {"query": q, "numResults": min(count, EXA_MAX_RESULTS), "includeDomains": list(VIDEO_DOMAINS),
            "userLocation": country}
    data = await _post(EXA_SEARCH_URL, {"x-api-key": str(app_config.EXA_API_KEY)}, body)
    items: list[DiscoverItem] = []
    for raw in data.get("results") or []:
        if not isinstance(raw, dict):
            continue
        url = str(raw.get("url") or "")
        items.append(DiscoverItem(
            kind="video", id=f"video:{raw.get('id') or url}", title=str(raw.get("title") or url), url=url,
            source=hostname(url), thumbnail=raw.get("image") or None, favicon=raw.get("favicon") or None,
            published=raw.get("publishedDate") or None, author=raw.get("author") or None,
            video={"creator": raw.get("author") or None, "publisher": hostname(url),
                   "original_thumbnail": raw.get("image") or None},
        ))
    return items


def _hours(entry: dict[str, Any]) -> dict[str, str]:
    """One ``openingHours`` day (``{"day": "Monday", "hours": "7 AM to 10 PM"}``) as Brave's ``current_day`` entry."""
    day = str(entry.get("day") or "")
    opens, _, closes = str(entry.get("hours") or "").partition(" to ")
    return {"abbr_name": day[:3], "full_name": day, "opens": opens, "closes": closes}


def _place_item(raw: dict[str, Any]) -> DiscoverItem:
    location = raw.get("location") or {}
    url = str(raw.get("website") or raw.get("url") or "")
    place_id = raw.get("placeId") or url
    today = datetime.now().strftime("%A")
    hours = [_hours(h) for h in raw.get("openingHours") or [] if isinstance(h, dict) and h.get("day") == today]
    return DiscoverItem(
        kind="place", id=f"place:{place_id}", title=str(raw.get("title") or ""), url=url, source=hostname(url),
        description=str(raw.get("categoryName") or ""), thumbnail=raw.get("imageUrl") or None,
        place={
            "place_id": place_id,
            "address": raw.get("address"),
            "latitude": location.get("lat"),
            "longitude": location.get("lng"),
            "phone": raw.get("phone"),
            "rating": raw.get("totalScore"),
            "review_count": raw.get("reviewsCount"),
            "price_range": raw.get("price"),
            "categories": raw.get("categories") or [],
            "hours_today": [h for h in hours if h["closes"]],
            "maps_url": raw.get("url"),
            "closed": bool(raw.get("permanentlyClosed") or raw.get("temporarilyClosed")),
            "pictures": [raw["imageUrl"]] if raw.get("imageUrl") else [],
        },
    )


async def apify_places(q: str, count: int, location: FeedLocation | None) -> list[DiscoverItem]:
    """Google Maps places for ``q`` near ``location`` (coordinates, or a place name) through Apify."""
    run_input: dict[str, Any] = {
        "searchStringsArray": [q], "maxCrawledPlacesPerSearch": count, "language": "en",
        "scrapePlaceDetailPage": False, "maxImages": 0, "maxReviews": 0,
    }
    loc = location or FeedLocation()
    if loc.latitude is not None and loc.longitude is not None:
        run_input["customGeolocation"] = {"type": "Point", "coordinates": [loc.longitude, loc.latitude],
                                          "radiusKm": (loc.radius_m or 5000) / 1000}
    elif loc.location:
        run_input["locationQuery"] = loc.location
    params = {"fields": APIFY_PLACE_FIELDS, "clean": "true"}
    url = APIFY_RUN_SYNC_URL.format(actor=app_config.APIFY_PLACES_ACTOR)
    data = await _post(url, {"Authorization": f"Bearer {app_config.APIFY_TOKEN}"}, run_input, params)
    return [_place_item(raw) for raw in data if isinstance(raw, dict)][:count] if isinstance(data, list) else []


class ScholarlyWork(TypedDict):
    """A document of Quickwit's ``scholarly`` index, which leaves out the fields a work does not have."""

    url: str
    title: str
    abstract: NotRequired[str]
    authors: NotRequired[list[str | None]]
    venue: NotRequired[str]
    published: NotRequired[str]
    type: NotRequired[str]
    topic: NotRequired[str]
    cited_by_count: NotRequired[int]
    pdf_url: NotRequired[str]
    language: NotRequired[str]


class EntertainmentWork(TypedDict):
    """A document of Quickwit's ``entertainment`` index."""

    url: str
    title: str
    kind: str
    summary: NotRequired[str]


class WebPage(TypedDict):
    """A document of Quickwit's ``web`` index (without its text, which is not stored)."""

    url: str
    site: str
    title: str
    summary: str
    crawled: str
    news: bool


class OfficialSite(TypedDict):
    """A document of Quickwit's ``sites`` index, which leaves out the summary a site does not have."""

    url: str
    site: str
    title: str
    summary: NotRequired[str]


class ExternalIds(TypedDict):
    DOI: NotRequired[str]


class PaperAuthor(TypedDict):
    name: str


class OpenAccessPdf(TypedDict):
    url: str


class SemanticScholarPaper(TypedDict):
    """The ``SEMANTIC_SCHOLAR_FIELDS`` of a paper (``FullPaper`` in api.semanticscholar.org/graph/v1/swagger.json)."""

    url: str
    title: str
    externalIds: NotRequired[ExternalIds | None]
    abstract: NotRequired[str | None]
    venue: NotRequired[str | None]
    year: NotRequired[int | None]
    publicationDate: NotRequired[str | None]
    authors: NotRequired[list[PaperAuthor] | None]
    citationCount: NotRequired[int | None]
    openAccessPdf: NotRequired[OpenAccessPdf | None]
    publicationTypes: NotRequired[list[str] | None]
    fieldsOfStudy: NotRequired[list[str] | None]


class SemanticScholarPapers(TypedDict):
    data: NotRequired[list[SemanticScholarPaper]]


def _scholarly_item(work: ScholarlyWork) -> DiscoverItem:
    published = str(work.get("published") or "")[:10]
    return DiscoverItem(
        kind="scholarly", id=f"scholarly:{work['url']}", title=work["title"], url=work["url"],
        source=work.get("venue") or hostname(work["url"]), description=work.get("abstract") or "",
        published=published or None, author=", ".join(name for name in work.get("authors") or [] if name) or None,
        language=work.get("language"),
        work={"type": work.get("type"), "topic": work.get("topic"), "cited_by_count": work.get("cited_by_count"),
              "pdf_url": work.get("pdf_url"), "database": "OpenAlex"},
    )


def _semantic_scholar_item(paper: SemanticScholarPaper) -> DiscoverItem:
    ids, pdf, year = paper.get("externalIds"), paper.get("openAccessPdf"), paper.get("year")
    doi = ids.get("DOI") if ids else None
    url = f"https://doi.org/{doi.lower()}" if doi else paper["url"]
    return DiscoverItem(
        kind="scholarly", id=f"scholarly:{url}", title=paper["title"], url=url,
        source=paper.get("venue") or hostname(url), description=paper.get("abstract") or "",
        published=paper.get("publicationDate") or (str(year) if year else None),
        author=", ".join(author["name"] for author in paper.get("authors") or []) or None,
        work={"type": next(iter(paper.get("publicationTypes") or []), None),
              "topic": next(iter(paper.get("fieldsOfStudy") or []), None), "cited_by_count": paper.get("citationCount"),
              "pdf_url": (pdf["url"] or None) if pdf else None, "database": "Semantic Scholar"},
    )


async def semantic_scholar_items(q: str, count: int) -> list[DiscoverItem]:
    """Semantic Scholar's papers for ``q``, in its own relevance order."""
    key = app_config.SEMANTIC_SCHOLAR_API_KEY
    params = {"query": q, "limit": str(count), "fields": SEMANTIC_SCHOLAR_FIELDS}
    found: SemanticScholarPapers = await _request("GET", SEMANTIC_SCHOLAR_SEARCH_URL,
                                                  {"x-api-key": key} if key else {}, None, params)
    return [_semantic_scholar_item(paper) for paper in found.get("data", [])]


def _entertainment_item(work: EntertainmentWork) -> DiscoverItem:
    return DiscoverItem(
        kind="entertainment", id=f"entertainment:{work['url']}", title=work["title"], url=work["url"],
        source="Wikipedia", description=work.get("summary") or "", work={"type": work["kind"]},
    )


def _web_item(page: WebPage) -> DiscoverItem:
    """A page of the web, with the day Common Crawl saved it: its own date is not known."""
    kind = "article" if page["news"] else "web"
    return DiscoverItem(kind=kind, id=f"{kind}:{page['url']}", title=page["title"], url=page["url"], source=page["site"],
                        description=page["summary"], age=f"Saved {datetime.fromisoformat(page['crawled']):%b %-d, %Y}")


def _site_item(site: OfficialSite) -> DiscoverItem:
    return DiscoverItem(kind="web", id=f"web:{site['url']}", title=site["title"], url=site["url"], source=site["site"],
                        description=site.get("summary") or "", work={"type": "official site"})


async def _quickwit(index: str, body: dict[str, Any]) -> list[Any]:
    data = await _post(f"{app_config.QUICKWIT_URL}/api/v1/_elastic/{index}/_search", {}, body)
    return [hit["_source"] for hit in data["hits"]["hits"]]


async def quickwit_items(kind: str, q: str, count: int) -> list[DiscoverItem]:
    """The best BM25 matches for ``q`` in the section's indexes, each with all of its words in one field."""
    query: dict[str, Any] = {"multi_match": {"query": q, "fields": QUICKWIT_SECTIONS[kind], "operator": "AND"}}
    if kind == "news":
        query = {"bool": {"must": [query], "filter": [{"term": {"news": "true"}}]}}
    item = {"web": _web_item, "news": _web_item, "scholarly": _scholarly_item, "entertainment": _entertainment_item}[kind]
    found = await _quickwit(QUICKWIT_WEB if kind in ("web", "news") else kind, {"query": query, "sort": ["_score"], "size": count})
    return [item(source) for source in found]


async def _page_document(item: DiscoverItem, news: bool) -> dict[str, Any]:
    """What ``web`` keeps of the page: the fields of ren-mobile ``deploy/vm/quickwit/indexes/web.yaml``."""
    page = await extract_article(item.url)
    return {"url": item.url, "site": hostname(item.url), "title": page["title"] or item.title, "summary": item.description,
            "text": page["text"], "crawled": datetime.now(UTC).date().isoformat(), "news": news}


async def save_pages(items: list[DiscoverItem], *, news: bool) -> None:
    """Download the pages the search agent found and add the ones the engine lacks to its ``web`` index, which the next
    search reads (quickwit.io/docs/reference/rest-api#ingest-data-into-an-index). A page that refuses the reader is left out."""
    from agent.api.core.provider_clients import shared_http_client

    if not items or not app_config.QUICKWIT_URL:
        return
    urls = [item.url for item in items]
    have = {page["url"] for page in await _quickwit(QUICKWIT_WEB, {"query": {"terms": {"url": urls}}, "size": len(urls)})}
    pages = await asyncio.gather(*(_page_document(item, news) for item in items if item.url not in have), return_exceptions=True)
    documents = [json.dumps(page) for page in pages if not isinstance(page, BaseException)]
    logger.info("pages=<%d>, saved=<%d> | saving found pages", len(pages), len(documents))
    if documents:
        response = await shared_http_client().post(f"{app_config.QUICKWIT_URL}/api/v1/web/ingest", content="\n".join(documents))
        _ = response.raise_for_status()


class SiteSearch(BaseModel):
    site: str = Field(description="The website's domain, such as rei.com")
    words: str = Field(description="Words its pages about this have in their address, lower case, joined by *: hiking*boot")


@tool(name="web_search")
async def search_sites(query: str, sites: list[SiteSearch]) -> list[dict[str, str | None]]:
    """Find pages on websites you name and read what each says about itself: its title, description, picture and date.
    The pages come from each website's own list of its pages, as it is at this moment. Name every website likely to have
    good pages about this, a dozen or more, in one call.

    Args:
        query: What the pages are to be about.
        sites: The websites, each with the words to look for in its pages' addresses.
    """
    from crawl4ai import AsyncUrlSeeder, SeedingConfig

    public: set[str] = set()

    async def only_public(request: httpx.Request) -> None:
        """Sites and their lists of pages name the addresses, so none may be of a private network."""
        request.url = request.url.copy_with(scheme="https")
        if request.url.host not in public:
            try:
                _ = await public_address(str(request.url))
            except NonRetryableSourceError as error:
                raise httpx.UnsupportedProtocol(str(error), request=request) from error
            public.add(request.url.host)

    pages: list[dict[str, str | None]] = []
    # Ten workers a site are Crawl4AI's documented default (docs.crawl4ai.com/core/url-seeding); its code has 1,000.
    async with httpx.AsyncClient(http2=True, event_hooks={"request": [only_public]}) as client:
        searches = [asyncio.create_task(AsyncUrlSeeder(client=client).urls(site.site, SeedingConfig(
            source="sitemap", pattern=f"*{site.words}*", extract_head=True, query=query, max_urls=SITE_PAGES,
            concurrency=10))) for site in sites]
        try:
            for search in asyncio.as_completed(searches, timeout=SITES_SECONDS):
                try:
                    found = await search
                except TimeoutError:
                    break
                except Exception as error:
                    logger.info("error=<%s> | a site's pages could not be listed", error)
                    continue
                for page in found:
                    if page["status"] == "valid":
                        head = page["head_data"]
                        meta = head.get("meta", {})
                        pages.append({"url": page["url"], "title": head.get("title") or meta.get("og:title"),
                                      "description": meta.get("description") or meta.get("og:description"),
                                      "image": meta.get("og:image"), "published": meta.get("article:published_time")})
                if len(pages) >= TAB_RESULTS:
                    break
        finally:
            for running in searches:
                _ = running.cancel()
            _ = await asyncio.gather(*searches, return_exceptions=True)
    return pages


async def web_items(q: str, count: int) -> list[DiscoverItem]:
    """The official site ``q`` names, the best known when several share the name, then the best pages of the web."""
    named = {"query": {"match": {"names": q}}, "sort": [{"sitelinks": "desc"}], "size": 1}
    sites, pages = await asyncio.gather(_quickwit("sites", named), quickwit_items("web", q, count))
    items = {item.url: item for item in [*pages, *map(_site_item, sites)]}
    return [*(items.pop(site["url"]) for site in sites), *items.values()]


async def scholarly_items(q: str, count: int) -> tuple[list[DiscoverItem], WebSearchError | None]:
    """Semantic Scholar's papers, then Quickwit's that are not among them; with one of the two down, the other's and its error."""
    searches: list[Coroutine[Any, Any, list[DiscoverItem]]] = [semantic_scholar_items(q, count)]
    if app_config.QUICKWIT_URL:
        searches.append(quickwit_items("scholarly", q, count))
    items: dict[str, DiscoverItem] = {}
    errors: list[WebSearchError] = []
    for found in await asyncio.gather(*searches, return_exceptions=True):
        if isinstance(found, WebSearchError):
            errors.append(found)
        elif isinstance(found, BaseException):
            raise found
        else:
            for item in found:
                _ = items.setdefault(item.url, item)
    if len(errors) == len(searches):
        raise errors[0]
    return list(items.values()), errors[0] if errors else None


def _error_payload(error: WebSearchError) -> dict[str, Any]:
    return {"code": error.code, "message": str(error), "status": error.status, "retry_after": None}


async def run_web_section(section: SectionRequest, location: FeedLocation | None, country: str) -> FeedSection:
    """One section from Exa, Apify, Semantic Scholar or Quickwit; a failure is that section's error, never the page's."""
    try:
        if section.kind == "rich":
            raise WebSearchError("unsupported", "Instant answers come from Brave, which is off", status=501)
        if not section.q:
            raise WebSearchError("invalid_request", f"{section.kind} needs a query", status=422)
        if section.kind == "scholarly":
            items, error = await scholarly_items(section.q, section.count)
            return FeedSection(kind=section.kind, q=section.q, status="ok", items=items,
                               error=_error_payload(error) if error else None)
        name, key = section_provider(section.kind)
        if not key:
            raise WebSearchError("not_configured", f"{name} is not set up for {section.kind}", status=503)
        if section.kind == "videos":
            items = await exa_videos(section.q, section.count, country)
        elif section.kind == "web":
            items = await web_items(section.q, section.count)
        elif section.kind in QUICKWIT_SECTIONS:
            items = await quickwit_items(section.kind, section.q, section.count)
        else:
            items = await apify_places(section.q, section.count, location)
        return FeedSection(kind=section.kind, q=section.q, status="ok", items=items)
    except WebSearchError as error:
        return FeedSection(kind=section.kind, q=section.q, status="error", error=_error_payload(error))


async def run_feed_section(client: BraveClient, section: SectionRequest, location: FeedLocation | None,
                           country: str) -> FeedSection:
    """Brave for its sections while ``RON_BRAVE_TOOLS=1``; for the rest Quickwit, Semantic Scholar, Exa and Apify."""
    if app_config.brave_tools_enabled() and section.kind not in NOT_BRAVES:
        return await run_section(client, section, location, country)
    return await run_web_section(section, location, country)


async def build_feed(client: BraveClient, request: FeedRequest) -> list[FeedSection]:
    return list(await asyncio.gather(*(run_feed_section(client, s, request.location, request.country)
                                       for s in request.sections)))


async def exa_answer(q: str, country: str) -> AsyncIterator[tuple[str, Any]]:
    """Exa's streamed answer: ``("text", str)`` deltas, ``("citations", list[dict])`` and ``("cost", dict)``."""
    from agent.api.core.provider_clients import shared_http_client

    body = {"query": q, "stream": True, "userLocation": country}
    headers = {"x-api-key": str(app_config.EXA_API_KEY), "Accept": "text/event-stream"}
    client = shared_http_client()
    try:
        async with client.stream("POST", EXA_ANSWER_URL, headers=headers, json=body) as response:
            if response.status_code >= 400:
                text = (await response.aread()).decode(errors="replace")
                raise WebSearchError("rate_limited" if response.status_code == 429 else "upstream",
                                     f"api.exa.ai answered {response.status_code}: {text[:300]}",
                                     status=response.status_code)
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data or data == "[DONE]":
                    continue
                chunk = json.loads(data)
                if not isinstance(chunk, dict):
                    continue
                if "tag" in chunk and "payload" in chunk:
                    raise WebSearchError("upstream", f"Exa: {chunk['tag']}: {chunk['payload']}", status=502)
                for choice in chunk.get("choices") or []:
                    content = ((choice or {}).get("delta") or {}).get("content")
                    if content:
                        yield "text", content
                citations = chunk.get("citations")
                if isinstance(citations, list) and citations:
                    yield "citations", [c for c in citations if isinstance(c, dict)]
                if "costDollars" in chunk:
                    yield "cost", {"costDollars": chunk["costDollars"], "requestId": chunk.get("requestId")}
    except httpx.HTTPError as error:
        raise WebSearchError("upstream", f"api.exa.ai: {error}", status=502) from error
