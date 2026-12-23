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

## Commands

```bash
uv run python -m app.evaluation.run                 # deterministic, no OpenAI calls
uv run python -m app.evaluation.run --live          # live model and providers; costs money
uv run pytest -m unit
uv run pytest -m integration                        # needs TEST_DATABASE_URL (database name ends with _test)
```

Options: `--dataset`, `--fixtures`, `--discovery`. The command exits 0 only when accuracy is at least 0.90. It saves the run and each case result in PostgreSQL.

## Fixtures

- `fixtures/tool-discovery.json` holds tool schemas captured from the real providers.
- `fixtures/baseline-v1-decisions.json` holds hand-authored recorded decisions and canned tool results for all 20 cases. It is synthetic.

## Measured results

- 2026-12-23, deterministic mode, dataset `baseline-v1`: 20 of 20 cases passed (100%). This checks the harness, the category mapping and the persistence. It does **not** measure a live model, because the decisions are recorded by hand.
- Live mode: not run. It needs a real OpenAI key.

## Secondary manual groundedness review

Select at least ten representative answers. Compare each factual claim with the corresponding retrieved tool output.

- `1`: all material factual claims are supported by the retrieved data; missing fields are not invented.
- `0`: one or more material claims are unsupported, contradicted or fabricated.

Record reviewer, review date, case identifier, score and brief evidence. This is a manual qualitative assessment. Do not describe it as an automated metric.


## Groundedness review file

The dashboard reads `evaluation/groundedness-reviews.json` (setting `EVALUATION_GROUNDEDNESS_FILE`). Format:

```json
{"rubric_version": "1", "reviewer": "name", "review_date": "YYYY-MM-DD",
 "reviews": [{"case_id": "W01", "score": 1, "explanation": "optional"}]}
```

Scores must be 0 or 1. A missing or invalid file shows "No groundedness review recorded yet". The dashboard never invents a result.

## Dashboard and Run evaluation

`GET /api/v1/evaluations`, `GET /api/v1/evaluations/groundedness` and `POST /api/v1/evaluations/run` back the dashboard. The run action is deterministic only (recorded fixtures, no OpenAI or provider calls). One run at a time. A 60-second cooldown (`EVALUATION_RUN_COOLDOWN_SECONDS`) returns `409 EVALUATION_BUSY`. The endpoint has no authentication. Live runs stay CLI-only (`--live`).

## Groundedness review status

Not performed. It needs ten real answers from a live run. Follow `groundedness-rubric.md` after a live run.
