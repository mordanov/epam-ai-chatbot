# ADR-003: Deterministic tool-selection evaluation

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

The assignment requires at least one evaluation metric and a small dataset. Live OpenAI and MCP calls are variable, slow and may incur costs. Tool choice is observable at the function-call boundary.

## Decision

Use Tool Selection Accuracy with exact-set matching of expected and actual tool categories (`weather`, `news`). Keep a versioned dataset with at least 20 cases. Unit evaluation uses deterministic fixtures/mocks. Live integration tests are separate.

Target is at least 90%, but the report must show measured results and failed cases. Add a manual groundedness rubric for at least 10 answers as a secondary qualitative criterion.

## Consequences

- The metric is reproducible and low-cost.
- It evaluates routing/tool choice, not every aspect of answer quality.
- Groundedness review is documented as manual.
- A live evaluation mode, if added, must be explicit and must report model and prompt versions.
