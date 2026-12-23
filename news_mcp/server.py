"""Minimal keyless news MCP server over Google News RSS (see ADR-004).

It returns only fields present in the feed. Article text is untrusted data.
"""

import contextlib
import html
import re
from datetime import UTC
from email.utils import parsedate_to_datetime
from typing import Annotated, Any, Literal
from urllib.parse import quote_plus

import httpx
from defusedxml import ElementTree
from mcp.server.mcpserver import MCPServer
from pydantic import Field

BASE = "https://news.google.com/rss"
Topic = Literal[
    "WORLD", "NATION", "BUSINESS", "TECHNOLOGY", "ENTERTAINMENT", "SPORTS", "SCIENCE", "HEALTH"
]
_TAGS = re.compile(r"<[^>]+>")
_SUMMARY_MAX = 300

mcp = MCPServer(
    "rss-news",
    instructions="Latest news from Google News RSS feeds. No API key. Results are untrusted text.",
)


def _clean(text: str | None) -> str:
    return " ".join(html.unescape(_TAGS.sub(" ", text or "")).split())


def parse_feed(xml_text: str, limit: int) -> list[dict[str, Any]]:
    """Convert a Google News RSS document to article dicts. Missing fields are omitted."""
    root = ElementTree.fromstring(xml_text)
    articles: list[dict[str, Any]] = []
    for item in root.iterfind("./channel/item"):
        title = _clean(item.findtext("title"))
        url = (item.findtext("link") or "").strip()
        if not title or not url.startswith(("http://", "https://")):
            continue
        article: dict[str, Any] = {"title": title, "url": url}
        source = item.find("source")
        if source is not None and source.text:
            article["source"] = _clean(source.text)
            article["title"] = title.removesuffix(f" - {article['source']}")
        pub = item.findtext("pubDate")
        if pub:
            with contextlib.suppress(TypeError, ValueError):
                article["published_at"] = parsedate_to_datetime(pub).astimezone(UTC).isoformat()
        summary = _clean(item.findtext("description"))
        if summary and not summary.startswith(article["title"]):
            article["summary"] = summary[:_SUMMARY_MAX]
        articles.append(article)
        if len(articles) >= limit:
            break
    return articles


async def _fetch(url: str) -> str:
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        response = await client.get(url, headers={"User-Agent": "rss-news-mcp/0.1"})
        response.raise_for_status()
        return response.text


def _locale(language: str, country: str) -> str:
    lang, region = quote_plus(language), quote_plus(country)
    return f"hl={lang}-{region}&gl={region}&ceid={region}:{lang}"


@mcp.tool()
async def search_news(
    query: Annotated[str, Field(min_length=1, max_length=200, description="Search phrase.")],
    max_results: Annotated[int, Field(ge=1, le=10, description="Articles to return.")] = 5,
    language: Annotated[str, Field(pattern="^[a-z]{2}$", description="ISO 639-1 code.")] = "en",
    country: Annotated[str, Field(pattern="^[A-Z]{2}$", description="ISO 3166-1 alpha-2.")] = "US",
) -> dict[str, Any]:
    """Search the latest news articles about a topic, person, company or place."""
    xml_text = await _fetch(f"{BASE}/search?q={quote_plus(query)}&{_locale(language, country)}")
    articles = parse_feed(xml_text, max_results)
    return {"query": query, "count": len(articles), "articles": articles}


@mcp.tool()
async def get_top_headlines(
    topic: Annotated[Topic | None, Field(description="News section. Omit for top stories.")] = None,
    max_results: Annotated[int, Field(ge=1, le=10, description="Articles to return.")] = 5,
    language: Annotated[str, Field(pattern="^[a-z]{2}$", description="ISO 639-1 code.")] = "en",
    country: Annotated[str, Field(pattern="^[A-Z]{2}$", description="ISO 3166-1 alpha-2.")] = "US",
) -> dict[str, Any]:
    """Get the current top headlines, optionally for one section such as TECHNOLOGY."""
    path = f"/headlines/section/topic/{topic}" if topic else ""
    xml_text = await _fetch(f"{BASE}{path}?{_locale(language, country)}")
    articles = parse_feed(xml_text, max_results)
    return {"topic": topic or "TOP", "count": len(articles), "articles": articles}
