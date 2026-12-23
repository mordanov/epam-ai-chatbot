# ADR-002: Backend-owned MCP clients

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

The application needs MCP integration, robust observability and reproducible evaluation. A direct hosted MCP integration by the LLM provider would hide important execution details from the application and make tool-call persistence and tests less explicit.

## Decision

FastAPI backend manages MCP sessions using the official Python MCP SDK. It discovers tool definitions, namespaces and adapts them to OpenAI function schemas. It executes function calls and sends corresponding outputs back to the Responses API.

Preferred remote transport is Streamable HTTP where supported by the selected MCP server and SDK version. Confirm compatibility during the implementation and record the actual SDK/server versions and discovered tool schemas.

## Consequences

- Application controls timeouts, tool results, persistence and error handling.
- MCP lifecycle management must be implemented carefully.
- Tool schemas must be adapted without losing required parameters.
- Provider outages can be isolated independently.
- Do not implement MCP protocol manually.
