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
from typing import TYPE_CHECKING, Annotated, Any, Literal, NotRequired, TypedDict

import httpx

from pydantic import Field
from strands import tool

from agent.api.core import config as app_config
from agent.api.core.articles import NonRetryableSourceError, extract_article, public_address
from agent.api.core.brave_search import (
    BraveClient,
    DiscoverItem,
    FeedLocation,
    FeedRequest,
    FeedSection,
    ItemKind,
    SectionRequest,
    RateLimiter,
    hostname,
    run_section,
)

if TYPE_CHECKING:
    from crawl4ai import CrawlResult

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
#: Our own limits: the seconds a website has to send its page, and the pages one website may add by its links.
PAGE_SECONDS = 10
SITE_PAGES = 10
#: How Oubli names itself to the websites it reads, whose rules for automated readers it follows.
USER_AGENT = "Oubli"
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
#: OpenStreetMap's search allows one request a second for the whole app, and asks that its answers be kept
#: (operations.osmfoundation.org/policies/nominatim).
_nominatim = RateLimiter(1)
_places: dict[str, list[DiscoverItem]] = {}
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


SectionName = Literal["web", "news", "videos", "entertainment", "scholarly"]


class SitePage(TypedDict):
    section: Annotated[SectionName, Field(
        description="The section of the results page it is for")]
    address: Annotated[str, Field(description="Full https address of the website's own page about this, such as "
                                              "https://www.rei.com/c/hiking-boots")]


class NominatimPlace(TypedDict):
    """A place in Nominatim's ``jsonv2`` (nominatim.org/release-docs/latest/api/Output)."""

    osm_type: str
    osm_id: int
    name: str
    display_name: str
    lat: str
    lon: str
    type: str
    extratags: dict[str, str] | None


def _found_item(section: SectionName, url: str, title: str, meta: dict[str, str | None]) -> DiscoverItem:
    """A page Crawl4AI read, as its own head describes it."""
    kind: ItemKind = "article" if section == "news" else "video" if section == "videos" else section
    published = meta.get("article:published_time")
    return DiscoverItem(kind=kind, id=f"{kind}:{url}", title=title, url=url, source=hostname(url), thumbnail=meta.get("og:image"),
                        description=meta.get("description") or meta.get("og:description") or "",
                        published=published, age=published, author=meta.get("author"))


async def _site_pages(query: str, sites: list[SitePage]) -> dict[str, list[DiscoverItem]]:
    """The pages at ``sites``, and the ones they link to whose link holds a word of ``query``."""
    from crawl4ai import AsyncUrlSeeder, SeedingConfig
    from crawl4ai.utils import RobotsParser

    robots = RobotsParser()
    public: set[str] = set()

    async def allowed(request: httpx.Request) -> None:
        """Pages name these addresses, so none may be of a private network or closed to automated readers."""
        if request.url.host not in public:
            try:
                _ = await public_address(str(request.url))
            except (NonRetryableSourceError, OSError) as error:
                raise httpx.UnsupportedProtocol(str(error), request=request) from error
            public.add(request.url.host)
        if not await robots.can_fetch(str(request.url), USER_AGENT):
            raise httpx.UnsupportedProtocol("The website does not allow automated readers here", request=request)

    sections: dict[str, SectionName] = {site["address"]: site["section"] for site in sites}
    words = {word for word in query.lower().split() if len(word) > 3}
    found: dict[SectionName, dict[str, DiscoverItem]] = {}
    linked: dict[str, SectionName] = {}
    pages, _ = await _crawl(list(sections), pictures=False)
    for page in pages:
        section = sections[page.url]
        meta: dict[str, str | None] = page.metadata or {}
        if title := meta.get("title"):
            found.setdefault(section, {})[title] = _found_item(section, page.url, title, meta)
        matches: dict[str, int] = {}
        for link in (*page.links["internal"], *page.links["external"]):
            # A link of one or two words is a menu's.
            if len(link["text"].split()) > 2 and (count := sum(word in f"{link['text']} {link['href']}".lower() for word in words)):
                matches[link["href"].partition("#")[0].replace("http://", "https://", 1)] = count
        linked |= dict.fromkeys(sorted(matches, key=lambda url: matches[url], reverse=True)[:SITE_PAGES], section)
    async with httpx.AsyncClient(http2=True, headers={"User-Agent": USER_AGENT}, event_hooks={"request": [allowed]}) as client:
        heads = await AsyncUrlSeeder(client=client).extract_head_for_urls(
            [url for url in linked if url not in sections], SeedingConfig(extract_head=True, query=query, concurrency=20))
    for head in heads:
        if head["status"] == "valid" and (title := head["head_data"].get("title")):
            section = linked[head["original_url"]]
            _ = found.setdefault(section, {}).setdefault(title, _found_item(section, head["url"], title, head["head_data"]["meta"]))
    return {section: list(items.values()) for section, items in found.items()}


async def open_places(q: str) -> list[DiscoverItem]:
    """OpenStreetMap's places for ``q``, such as "cafe in Salt Lake City"."""
    if q not in _places:
        _ = await _nominatim.acquire()
        rows: list[NominatimPlace] = await _request("GET", NOMINATIM_SEARCH_URL, {"User-Agent": USER_AGENT}, None, {
            "q": q, "format": "jsonv2", "extratags": "1", "limit": "40"})
        _places[q] = [_open_place(row) for row in rows if row["name"]]
    return _places[q]


def _open_place(row: NominatimPlace) -> DiscoverItem:
    tags = row["extratags"] or {}
    maps_url = f"https://www.openstreetmap.org/{row['osm_type']}/{row['osm_id']}"
    url = tags.get("website") or tags.get("contact:website") or maps_url
    category = row["type"].replace("_", " ")
    return DiscoverItem(
        kind="place", id=f"place:{row['osm_type']}{row['osm_id']}", title=row["name"], url=url, source="OpenStreetMap",
        description=category, place={
            "address": row["display_name"], "latitude": float(row["lat"]), "longitude": float(row["lon"]),
            "phone": tags.get("phone") or tags.get("contact:phone"), "categories": [category], "maps_url": maps_url})


#: What ``search_sites`` streams to the results page before its answer to the model: a section and what it found for it.
FoundSection = tuple[str, list[DiscoverItem]]


@tool
async def search_sites(query: str, sites: list[SitePage], places: str | None = None) -> AsyncIterator[FoundSection | str]:
    """Search the live web with Crawl4AI and fill the results page. It reads the websites' own pages you name, as they are at
    this moment, follows their links about the search, and returns what each page says about itself. Name every page likely to
    be good, for every section of the results page, in one call: twenty or more for the web, and as many of news, video, film
    or book, and science websites as fit the search. A website's page on the subject, such as a guide, a category or a topic
    page, leads to more than its home page does. Not the result pages of search engines: they don't allow it.

    Args:
        query: What the pages are to be about.
        sites: The pages, each with its section.
        places: Only when the search is for places: one kind of place and where, as OpenStreetMap names it, such as
            "cafe in Salt Lake City".
    """
    # In a thread with a loop of its own: Crawl4AI reads long lists without giving way to the server's other work.
    listing = asyncio.create_task(asyncio.to_thread(lambda: asyncio.run(_site_pages(query, sites))))
    found: dict[str, list[DiscoverItem]] = {}
    if places:
        try:
            found["places"] = await open_places(places)
            yield "places", found["places"]
        except WebSearchError as error:
            logger.warning("error=<%s> | places could not be searched", error)
    found |= await listing
    # A page's own picture is a picture result: search engines' picture pages are closed to automated readers.
    found["images"] = [DiscoverItem(kind="image", id=f"image:{item.thumbnail}", title=item.title, url=item.url, source=item.source,
                                    thumbnail=item.thumbnail, image={"url": item.thumbnail})
                       for section in ("web", "news", "entertainment") for item in found.get(section, []) if item.thumbnail]
    for section, items in found.items():
        if section != "places":
            yield section, items
    yield json.dumps({"results": [
        {"section": section, "title": item.title, "url": item.url, "published": item.published, "description": item.description}
        | ({"address": item.place["address"]} if item.place else {})
        for section, items in found.items() if section != "images" for item in items]}, ensure_ascii=False)


def found_text(sections: dict[str, list[DiscoverItem]]) -> str:
    """What the engine has, for the model that writes the answer: papers by title alone, as their abstracts are long."""
    return "\n\n".join(f"## {section}\n" + "\n".join(
        f"- [{item.title}]({item.url})" + (f" ({item.published})" if item.published else "")
        + (f": {item.description}" if item.description and section != "scholarly" else "") for item in items)
        for section, items in sections.items() if items)


async def _crawl(addresses: list[str], pictures: bool) -> tuple[list[CrawlResult], list[dict[str, str]]]:
    """The pages at ``addresses`` that could be read, and why the others could not."""
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, DefaultMarkdownGenerator
    from crawl4ai.async_crawler_strategy import AsyncHTTPCrawlerStrategy

    pages: list[CrawlResult] = []
    failed: list[dict[str, str]] = []
    public: list[str] = []
    for address in addresses:
        try:
            # Pages name addresses too, so none may be of a private network.
            _ = await public_address(address)
            public.append(address)
        except (NonRetryableSourceError, OSError) as error:
            failed.append({"url": address, "error": str(error)})
    async with AsyncWebCrawler(crawler_strategy=AsyncHTTPCrawlerStrategy(), config=BrowserConfig(user_agent=USER_AGENT, verbose=False)) as crawler:
        for page in await crawler.arun_many(public, config=CrawlerRunConfig(
                verbose=False, check_robots_txt=True, page_timeout=PAGE_SECONDS * 1000,
                markdown_generator=DefaultMarkdownGenerator(options={"ignore_images": not pictures}))):
            if page.success:
                pages.append(page)
            else:
                failed.append({"url": page.url, "error": str(page.error_message)})
    return pages, failed


async def _read_pages(addresses: list[str], pictures: bool) -> str:
    pages, failed = await _crawl(addresses, pictures)
    return json.dumps({"results": [{"url": page.url, "title": (page.metadata or {}).get("title") or hostname(page.url),
                                    "text": page.markdown.raw_markdown if page.markdown else ""} for page in pages], "failed": failed}, ensure_ascii=False)


@tool(name="web_search")
def crawl_web(query: str, addresses: list[str], pictures: bool = False) -> str:
    """Search the live web with Crawl4AI. It reads the addresses you name, all at once, and returns each page's text with
    its links. Name the addresses likeliest to answer the query: pages you know, websites' own search pages and open databases
    with the query in the address; then, when you need more, pages their results link to. Not the result pages of search
    engines: they don't allow it, and an address whose site refuses automated readers comes back as failed. It reads web
    pages and JSON, not RSS; ask a database only for the fields and the number of results you need.

    Args:
        query: What you are looking for.
        addresses: Full https addresses that open without a key or a sign-in.
        pictures: Also return the addresses of the pictures on the pages.
    """
    # A plain function, which Strands runs in a thread: Crawl4AI reads pages without giving way to the server's other work.
    return asyncio.run(_read_pages(addresses, pictures))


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
