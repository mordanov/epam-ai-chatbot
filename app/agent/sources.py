"""Source links come only from provider output (FR-09). Nothing is invented here."""

from typing import Any

from app.agent.tool_registry import RegisteredTool

OPEN_METEO = {"kind": "weather", "name": "Open-Meteo", "url": "https://open-meteo.com/"}
MAX_SOURCES = 10
_URL_KEYS = ("url", "link")
_TITLE_KEYS = ("title", "name")


def _walk(value: Any, found: list[dict[str, str]]) -> None:
    if isinstance(value, dict):
        for key in _URL_KEYS:
            url = value.get(key)
            if isinstance(url, str) and url.startswith(("https://", "http://")):
                title = next((value[k] for k in _TITLE_KEYS if isinstance(value.get(k), str)), None)
                found.append({"kind": "news", "name": title or url, "url": url})
                break
        for child in value.values():
            _walk(child, found)
    elif isinstance(value, list):
        for child in value:
            _walk(child, found)


def extract_sources(tool: RegisteredTool, result: Any) -> list[dict[str, str]]:
    if tool.server == "weather":
        return [dict(OPEN_METEO)]
    found: list[dict[str, str]] = []
    _walk(result, found)
    return found


def merge_sources(
    existing: list[dict[str, str]], new: list[dict[str, str]]
) -> list[dict[str, str]]:
    seen = {s["url"] for s in existing}
    merged = list(existing)
    for source in new:
        if source["url"] not in seen and len(merged) < MAX_SOURCES:
            merged.append(source)
            seen.add(source["url"])
    return merged
