# ADR-004: In-repository news MCP server

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

The project needs a no-key news provider that speaks MCP over Streamable HTTP. No hosted public endpoint was found. The candidate package `google-news-trends-mcp` 0.2.10 starts only over stdio from its entry point. It also needs a Playwright Chromium download. Test calls failed with "SSE stream ended" and a missing browser executable.

## Decision

Ship a small MCP server in `news_mcp/`. It uses the official Python MCP SDK. It reads the public Google News RSS feed and parses it with `defusedxml`. It exposes `search_news` and `get_top_headlines`. Compose runs it as the `news-mcp` service from the application image. The backend still connects to it as an MCP client over Streamable HTTP (`NEWS_MCP_URL`).

## Consequences

- News tool discovery stays dynamic, and the backend code is the same as for any provider.
- The service sits on the internal Compose network. It needs outbound access only to the feed.
- This deviates from "providers are external dependencies". The repository now owns one provider.
- The feed terms allow personal and non-commercial use only. Check them before a public launch.
- Article links are Google News redirect URLs. The server returns only fields found in the feed.
- A different provider can replace it by changing `NEWS_MCP_URL` and the allowlist.
