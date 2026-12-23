import json

import pytest
from mcp.types import CallToolResult, ImageContent, TextContent

from app.agent.sources import MAX_SOURCES, extract_sources, merge_sources
from app.agent.tool_adapter import build_registered_tool
from app.mcp.results import bound_size, normalize_result

pytestmark = pytest.mark.unit


def test_structured_content_is_preferred() -> None:
    result = CallToolResult(
        content=[TextContent(type="text", text="markdown copy")], structured_content={"a": 1}
    )
    assert normalize_result(result, 1000) == {"a": 1}


def test_json_text_is_parsed_and_plain_text_kept() -> None:
    parsed = CallToolResult(content=[TextContent(type="text", text='{"x": [1]}')])
    assert normalize_result(parsed, 1000) == {"x": [1]}
    plain = CallToolResult(content=[TextContent(type="text", text="hello")])
    assert normalize_result(plain, 1000) == "hello"


def test_non_text_blocks_are_reported_not_embedded() -> None:
    result = CallToolResult(
        content=[
            TextContent(type="text", text="t"),
            ImageContent(type="image", data="AAAA", mime_type="image/png"),
        ]
    )
    assert normalize_result(result, 1000) == {"data": "t", "non_text_blocks_omitted": 1}


def test_oversized_output_is_truncated_and_stays_serializable() -> None:
    bounded = bound_size({"big": "x" * 5000}, 1000)
    assert bounded["truncated"] is True and bounded["original_bytes"] > 1000
    assert len(json.dumps(bounded).encode()) <= 1200


def test_weather_source_is_open_meteo() -> None:
    tool = build_registered_tool("weather", "f", "d", {})
    assert tool is not None
    assert extract_sources(tool, {"any": 1}) == [
        {"kind": "weather", "name": "Open-Meteo", "url": "https://open-meteo.com/"}
    ]


def test_news_sources_come_only_from_provider_urls() -> None:
    tool = build_registered_tool("news", "s", "d", {})
    assert tool is not None
    result = {
        "articles": [
            {"title": "A", "url": "https://example.com/a"},
            {"title": "B", "url": "javascript:alert(1)"},
            {"title": "C", "summary": "see https://evil.example/in-text"},
            {"title": "D", "link": "http://example.com/d"},
        ]
    }
    urls = [s["url"] for s in extract_sources(tool, result)]
    assert urls == ["https://example.com/a", "http://example.com/d"]


def test_merge_dedupes_and_caps() -> None:
    existing = [{"kind": "news", "name": "A", "url": "https://e.com/0"}]
    new = [{"kind": "news", "name": str(i), "url": f"https://e.com/{i}"} for i in range(30)]
    merged = merge_sources(existing, new)
    assert len(merged) == MAX_SOURCES
    assert len({s["url"] for s in merged}) == MAX_SOURCES
