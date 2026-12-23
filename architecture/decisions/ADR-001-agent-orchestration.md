# ADR-001: Single custom agent orchestrator

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

The assignment requires an agent orchestrator that chooses external tools. The application has two domains: weather and news. A multi-agent framework would add complexity without a demonstrated need.

## Decision

Implement one custom Python orchestrator using the OpenAI Responses API and function calling. The backend owns the tool-execution loop. Do not introduce LangChain, LangGraph or a multi-agent design in the MVP.

## Consequences

- The agent logic and iteration limit are visible and easy to evaluate.
- Tool selection can be measured by exact-set comparison.
- The backend must correctly correlate function-call IDs and function-call outputs.
- We own retry, timeout and error handling.
- A future orchestration framework can be evaluated if complexity grows.
