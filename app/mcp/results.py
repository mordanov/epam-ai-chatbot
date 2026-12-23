"""Turn MCP tool results into bounded, JSON-serializable values."""

import json
from typing import Any

from mcp.types import CallToolResult, TextContent


def normalize_result(result: CallToolResult, max_bytes: int) -> Any:
    """Prefer structured content; fall back to text blocks. Never exceed max_bytes."""
    value: Any
    if result.structured_content is not None:
        value = result.structured_content
    else:
        texts = [block.text for block in result.content if isinstance(block, TextContent)]
        joined = "\n".join(texts)
        try:
            value = json.loads(joined)
        except ValueError:
            value = joined
        skipped = len(result.content) - len(texts)
        if skipped:
            value = {"data": value, "non_text_blocks_omitted": skipped}
    return bound_size(value, max_bytes)


def bound_size(value: Any, max_bytes: int) -> Any:
    serialized = json.dumps(value, ensure_ascii=False, default=str)
    size = len(serialized.encode())
    if size <= max_bytes:
        return json.loads(serialized)  # guarantees JSON-serializable output
    preview = serialized.encode()[: max(max_bytes - 200, 0)].decode(errors="ignore")
    return {"truncated": True, "original_bytes": size, "preview": preview}
