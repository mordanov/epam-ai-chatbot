# Evaluation

## Purpose

Demonstrate a measurable quality criterion for the agent. The primary metric measures whether the agent selects the correct external tool categories for a user request.

## Primary metric: Tool Selection Accuracy

Normalize executed tools to categories:

- Any tool registered by the weather MCP server → `weather`.
- Any tool registered by the news MCP server → `news`.
- No tool calls → empty set.

A case passes only if the actual category set equals the expected category set. This catches both missing calls and unnecessary calls.

`accuracy = passed_cases / total_cases`

Acceptance target: at least 0.90. With 20 cases this means at least 18 exact matches. Report the measured value, denominator, failures and dataset version.

## Dataset

`datasets/baseline-v1.json` contains 20 synthetic cases: five weather, five news, five combined and five general. Expected categories are independent of provider-specific tool names.

## Deterministic execution

The default evaluation mode must be deterministic and must not call paid OpenAI endpoints. It evaluates fixtures representing recorded function-call decisions and uses mocked tool execution. It validates metric calculation, tool-category mapping and persistence.

If a live evaluation mode is added, require an explicit `--live` flag, print a cost/network warning, record model and prompt versions, and clearly label its results as live/non-deterministic.

## Suggested commands

The implementation should expose:

```bash
uv run python -m app.evaluation.run --dataset evaluation/datasets/baseline-v1.json
uv run pytest -m unit
uv run pytest -m integration
```

If the final module or CLI differs, update this document and README together.

## Secondary manual groundedness review

Select at least ten representative answers. Compare each factual claim with the corresponding retrieved tool output.

- `1`: all material factual claims are supported by the retrieved data; missing fields are not invented.
- `0`: one or more material claims are unsupported, contradicted or fabricated.

Record reviewer, review date, case identifier, score and brief evidence. This is a manual qualitative assessment. Do not describe it as an automated metric.
