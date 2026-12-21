"""A Document as a file: a standalone HTML page, a PDF printed from it by Playwright's Chromium, or a Word document
converted from it by pandoc (pypandoc_binary bundles pandoc).

The page is the editor's saved HTML (images are data URLs there), so all three carry the page's text, tables,
images and links; a workflow block keeps the outline of its steps, as the editor writes it for readers without the
editor.
"""
from __future__ import annotations

import asyncio
from datetime import date
import html
from pathlib import Path
import re
import tempfile
from typing import Final, Literal, TypedDict

ExportFormat = Literal["pdf", "html", "docx"]

MEDIA_TYPES: Final[dict[ExportFormat, str]] = {
    "pdf": "application/pdf",
    "html": "text/html; charset=utf-8",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

#: Oubli's look (``DESIGN.md``, ``tailwind.config.ts``): Clash Display for headings, Switzer for text, Fragment Mono for
#: labels, Panchang for the wordmark; ink #111114 on paper, one electric orange hairline, flat surfaces. Without the
#: network the page falls back to the system's fonts.
_FONTS: Final[tuple[str, ...]] = (
    "https://api.fontshare.com/v2/css?f[]=clash-display@400,500&f[]=switzer@400,500,600&f[]=panchang@300&display=swap",
    "https://fonts.googleapis.com/css2?family=Fragment+Mono&display=swap",
)

_STYLE: Final[str] = """
:root { --ink: #111114; --ink-2: #4C4A47; --muted: #76736E; --ember: #F05206; --rule: #DCD8D0; --surface: #F4F2EE; }
body { font-family: Switzer, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: var(--ink); line-height: 1.65;
       max-width: 46rem; margin: 2.5rem auto; padding: 0 1.25rem; font-size: 15px;
       font-feature-settings: "calt" 0, "case" 0; }
h1, h2, h3, h4 { font-family: "Clash Display", Switzer, sans-serif; font-weight: 500; line-height: 1.1;
                 letter-spacing: -0.025em; page-break-after: avoid; }
h1 { font-size: 2.1em; } h2 { font-size: 1.5em; margin-top: 2.2em; }
h3 { font-size: 1.18em; margin-top: 1.6em; }
.oubli-cover { padding: 0 0 1.8rem; margin-bottom: 2.2rem; border-bottom: 1px solid var(--ember); }
.oubli-mark { font-family: Panchang, "Clash Display", sans-serif; font-weight: 300; font-size: 0.8rem;
              letter-spacing: 0.34em; text-transform: uppercase; }
.oubli-mark span { color: var(--ember); }
.oubli-cover h1 { font-size: 3.1em; font-weight: 400; letter-spacing: -0.04em; line-height: 0.98; margin: 2.2rem 0 1rem; }
.oubli-date { font-family: "Fragment Mono", Menlo, monospace; font-size: 0.72em; letter-spacing: 0.16em;
              text-transform: uppercase; color: var(--muted); }
p, li { color: var(--ink); } li { margin: 0.25em 0; }
img { max-width: 100%; height: auto; border-radius: 4px; border: 1px solid var(--rule); }
table { border-collapse: collapse; width: 100%; margin: 1.2em 0; font-size: 0.9em; border-top: 1px solid var(--ink); }
th, td { padding: 0.6em 0.75em 0.6em 0; text-align: left; vertical-align: top; border-bottom: 1px solid var(--rule); }
th { font-family: "Fragment Mono", Menlo, monospace; font-weight: 400; font-size: 0.78em; letter-spacing: 0.12em;
     text-transform: uppercase; color: var(--muted); }
caption { caption-side: top; text-align: left; padding: 0 0 0.6em; font-family: "Fragment Mono", Menlo, monospace;
          font-size: 0.78em; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); }
blockquote { border-left: 1px solid var(--ember); margin: 1.4em 0; padding: 0.2em 1.2em; color: var(--ink-2);
             font-family: "Clash Display", Switzer, sans-serif; font-size: 1.12em; line-height: 1.4; }
pre { background: var(--surface); padding: 0.9em 1.1em; border-radius: 4px; overflow-x: auto; font-size: 0.86em; }
code { font-family: "Fragment Mono", Menlo, Consolas, monospace; }
a { color: var(--ink); text-decoration: underline; text-decoration-color: var(--ember); text-underline-offset: 0.2em; }
hr { border: none; border-top: 1px solid var(--rule); margin: 2em 0; }
img, table, pre, blockquote, workflow-block { page-break-inside: avoid; }
grid-block { display: block; } grid-block table { page-break-inside: auto; } grid-block tr { page-break-inside: avoid; }
@page { margin: 18mm 16mm 20mm; }
@media print { body { margin: 0 auto; font-size: 10.5pt; } }
"""

#: The PDF's footer on every page: the title and the page number, as Chromium's print templates fill them.
_FOOTER: Final[str] = (
    '<div style="width:100%;padding:0 16mm;display:flex;justify-content:space-between;'
    'font-family:\'Fragment Mono\',Menlo,monospace;font-size:7pt;letter-spacing:0.12em;text-transform:uppercase;color:#76736E">'
    '<span class="title"></span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
)


class ExportedFile(TypedDict):
    filename: str
    media_type: str
    data: bytes


def filename(title: str, extension: str) -> str:
    """The page's title as a file name."""
    stem = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", title).strip().strip(".") or "Untitled"
    return f"{stem[:120]}.{extension}"


def standalone_html(title: str, content: str) -> str:
    """The page as a complete HTML document: an Oubli cover with its title and date, then the page, in Oubli's look."""
    heading = html.escape(title)
    today = date.today().strftime("%B %-d, %Y")
    fonts = "".join(f'<link rel="stylesheet" href="{html.escape(url)}">' for url in _FONTS)
    return (
        "<!doctype html>\n<html><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{heading}</title>{fonts}<style>{_STYLE}</style></head>"
        f"<body><header class=\"oubli-cover\"><div class=\"oubli-mark\">Oubl<span>i</span></div><h1>{heading}</h1>"
        f"<div class=\"oubli-date\">{today}</div></header>\n{content}\n</body></html>\n"
    )


async def _pdf(page_html: str) -> bytes:
    from playwright.async_api import Error as PlaywrightError, async_playwright

    async with async_playwright() as playwright:
        args = ["--no-sandbox", "--disable-dev-shm-usage"]
        try:
            browser = await playwright.chromium.launch(headless=True, args=args)
        except PlaywrightError:
            # Playwright's own Chromium isn't installed (a desktop without `playwright install`): use Chrome, as the
            # reader does (core/articles.py).
            browser = await playwright.chromium.launch(channel="chrome", headless=True, args=args)
        try:
            page = await browser.new_page()
            await page.set_content(page_html, wait_until="load")
            await page.evaluate("document.fonts.ready")
            return await page.pdf(format="Letter", print_background=True, display_header_footer=True,
                                  header_template="<span></span>", footer_template=_FOOTER,
                                  margin={"top": "18mm", "bottom": "20mm", "left": "16mm", "right": "16mm"})
        finally:
            await browser.close()


def _docx(page_html: str) -> bytes:
    import pypandoc

    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "document.docx"
        pypandoc.convert_text(page_html, "docx", format="html", outputfile=str(output), sandbox=True)
        return output.read_bytes()


async def export_document(title: str, content: str, format: ExportFormat) -> ExportedFile:
    """The page as a PDF, HTML or Word file."""
    page_html = standalone_html(title, content)
    if format == "html":
        data = page_html.encode("utf-8")
    elif format == "pdf":
        data = await _pdf(page_html)
    else:
        data = await asyncio.to_thread(_docx, page_html)
    return {"filename": filename(title, format), "media_type": MEDIA_TYPES[format], "data": data}
