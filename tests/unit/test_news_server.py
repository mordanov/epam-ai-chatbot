import pytest

from news_mcp.server import parse_feed

pytestmark = pytest.mark.unit

FEED = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Big story - Reuters</title><link>https://news.google.com/rss/articles/abc</link>
<pubDate>Tue, 22 Dec 2026 05:43:45 GMT</pubDate>
<description>&lt;a href="x"&gt;Big story&lt;/a&gt;&amp;nbsp;&amp;nbsp;Reuters</description>
<source url="https://www.reuters.com">Reuters</source></item>
<item><title>No link</title></item>
<item><title>Unsafe</title><link>javascript:alert(1)</link></item>
<item><title>Second</title><link>https://example.com/2</link></item>
</channel></rss>"""


def test_parse_feed_keeps_only_provider_fields() -> None:
    articles = parse_feed(FEED, 10)
    assert [a["url"] for a in articles] == [
        "https://news.google.com/rss/articles/abc",
        "https://example.com/2",
    ]
    first = articles[0]
    assert first["title"] == "Big story"
    assert first["source"] == "Reuters"
    assert first["published_at"] == "2026-12-22T05:43:45+00:00"
    assert "published_at" not in articles[1] and "source" not in articles[1]


def test_parse_feed_respects_limit() -> None:
    assert len(parse_feed(FEED, 1)) == 1


def test_parse_feed_rejects_entity_bombs() -> None:
    bomb = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><rss><channel/></rss>'
    with pytest.raises(Exception):  # noqa: B017 - defusedxml raises its own error type
        parse_feed(bomb, 1)
