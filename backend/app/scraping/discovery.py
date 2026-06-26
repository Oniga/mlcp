import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urljoin

import feedparser
import httpx
from lxml import html as lxml_html

from app.models.source import Source

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MLCPBot/0.1; +https://mlcp.local)"}
# Romanian copyright law (Legea 8/1996, as amended by Legea 69/2022 transposing DSM Art. 15)
# exempts press-publication extracts of at most 120 characters from the publisher's
# related right — stay inside that bright line rather than relying on case-by-case
# "does it harm normal exploitation" arguments.
_SUMMARY_MAX_LENGTH = 120
# Some sources' feed generators occasionally emit raw control bytes inside text
# content, which breaks XML well-formedness ("not well-formed (invalid token)").
# Observed intermittently on stirileprotv's feed. Stripping them and retrying
# the parse recovers the feed without needing a source-specific workaround.
_ILLEGAL_XML_CHARS_RE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass
class CandidateArticle:
    url: str
    title: str | None = None
    published_at: datetime | None = None
    summary: str | None = None
    thumbnail_url: str | None = None
    author: str | None = None
    category: str | None = None


def truncate_summary(text: str) -> str:
    if len(text) <= _SUMMARY_MAX_LENGTH:
        return text
    # Reserve 1 character for the appended "…" so the result never exceeds
    # _SUMMARY_MAX_LENGTH (a plain slice + "…" can land 1 char over).
    limit = _SUMMARY_MAX_LENGTH - 1
    return (text[:limit].rsplit(" ", 1)[0] or text[:limit]) + "…"


def _strip_html(raw: str | None) -> str | None:
    if not raw:
        return None
    text = truncate_summary(lxml_html.fromstring(raw).text_content().strip())
    return text or None


def _entry_thumbnail(entry) -> str | None:
    for thumb in entry.get("media_thumbnail") or []:
        if thumb.get("url"):
            return thumb["url"]
    for link in [*(entry.get("enclosures") or []), *(entry.get("links") or [])]:
        if (link.get("type") or "").startswith("image/") and link.get("href"):
            return link["href"]
    return None


def _entry_category(entry) -> str | None:
    tags = entry.get("tags") or []
    return tags[0]["term"] if tags and tags[0].get("term") else None


def _refetch_and_sanitize(url: str) -> bytes | None:
    try:
        response = httpx.get(url, headers=_HEADERS, timeout=15, follow_redirects=True)
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    text = response.content.decode(response.encoding or "utf-8", errors="replace")
    return _ILLEGAL_XML_CHARS_RE.sub("", text).encode("utf-8")


def discover_rss(source: Source) -> list[CandidateArticle]:
    parsed = feedparser.parse(source.rss_url, request_headers=_HEADERS)
    if parsed.bozo and not parsed.entries:
        cleaned = _refetch_and_sanitize(source.rss_url)
        if cleaned is not None:
            parsed = feedparser.parse(cleaned)
    if parsed.bozo and not parsed.entries:
        raise parsed.get("bozo_exception") or ValueError(f"failed to parse feed: {source.rss_url}")
    candidates = []
    for entry in parsed.entries:
        link = entry.get("link")
        title = entry.get("title")
        if not link or not title:
            continue
        published_at = None
        if entry.get("published_parsed"):
            published_at = datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
        candidates.append(
            CandidateArticle(
                url=link,
                title=title,
                published_at=published_at,
                summary=_strip_html(entry.get("summary")),
                thumbnail_url=_entry_thumbnail(entry),
                author=entry.get("author"),
                category=_entry_category(entry),
            )
        )
    return candidates


def discover_html(source: Source) -> list[CandidateArticle]:
    if not source.link_selector:
        return []
    response = httpx.get(source.homepage_url, headers=_HEADERS, timeout=15, follow_redirects=True)
    response.raise_for_status()
    tree = lxml_html.fromstring(response.text)
    pattern = re.compile(source.link_selector)
    seen: set[str] = set()
    candidates = []
    for href in tree.xpath("//a/@href"):
        absolute_url = urljoin(source.homepage_url, href)
        if absolute_url in seen or not pattern.fullmatch(absolute_url):
            continue
        seen.add(absolute_url)
        candidates.append(CandidateArticle(url=absolute_url))
    return candidates


def discover_feed_url(homepage_url: str) -> str | None:
    """Fetches a bare homepage URL and looks for an RSS/Atom <link> tag in
    <head> — used for user-added private sources, where only the homepage is
    known (vs. curated sources, which already have a hand-picked rss_url)."""
    try:
        response = httpx.get(homepage_url, headers=_HEADERS, timeout=15, follow_redirects=True)
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    tree = lxml_html.fromstring(response.text)
    for feed_type in ("application/rss+xml", "application/atom+xml"):
        hrefs = tree.xpath(f"//link[@rel='alternate'][@type='{feed_type}']/@href")
        if hrefs:
            return urljoin(str(response.url), hrefs[0])
    return None


def discover(source: Source) -> list[CandidateArticle]:
    if source.scrape_strategy == "html_fallback":
        return discover_html(source)
    return discover_rss(source)
