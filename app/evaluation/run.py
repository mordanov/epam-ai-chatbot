"""CLI: uv run python -m app.evaluation.run [--dataset PATH] [--live]."""

import argparse
import asyncio
import sys
from pathlib import Path

from app.agent.llm import OpenAIResponsesClient
from app.agent.orchestrator import Orchestrator
from app.config import Settings, get_settings
from app.db import dispose, get_sessionmaker
from app.evaluation.dataset import CaseFile, DatasetFile, load_dataset
from app.evaluation.recorded import (
    FixtureExecutor,
    FixtureRegistry,
    RecordedLLM,
    load_fixtures,
)
from app.evaluation.runner import OrchestratorFactory, RunReport, run_evaluation
from app.logging import configure_logging
from app.mcp.manager import McpManager

TARGET = 0.90
LIVE_WARNING = (
    "WARNING: --live sends every question to the OpenAI API and calls the real MCP providers.\n"
    "         This costs money, needs network access and is NOT deterministic."
)
DETERMINISTIC_NOTE = (
    "Mode: deterministic. Model decisions are recorded fixtures and tool execution is mocked.\n"
    "This validates the metric, category mapping and persistence. It does not measure a live model."
)


def format_report(report: RunReport) -> str:
    lines = [
        f"Dataset: {report.dataset}   Mode: {report.mode}   Model: {report.model_name}",
        f"Run id: {report.run_id}",
        "",
        f"{'case':<5} {'category':<9} {'expected':<14} {'actual':<14} result",
    ]
    for o in report.outcomes:
        verdict = "PASS" if o.passed else f"FAIL{' (' + o.error + ')' if o.error else ''}"
        lines.append(
            f"{o.case_id:<5} {o.category:<9} {','.join(o.expected) or '-':<14} "
            f"{','.join(o.actual) or '-':<14} {verdict}"
        )
    total = len(report.outcomes)
    score = report.accuracy
    lines += [
        "",
        f"Tool Selection Accuracy: {report.passed}/{total} = "
        f"{'n/a' if score is None else f'{score:.2%}'} (target >= {TARGET:.0%}): "
        f"{'MET' if score is not None and score >= TARGET else 'NOT MET'}",
    ]
    return "\n".join(lines)


def _deterministic_factory(
    dataset: DatasetFile, fixtures_path: Path, discovery_path: Path, s: Settings
) -> OrchestratorFactory:
    fixtures = load_fixtures(fixtures_path)
    missing = [c.id for c in dataset.cases if c.id not in fixtures.decisions]
    if missing:
        raise SystemExit(f"No recorded decision for cases: {', '.join(missing)}")
    registry = FixtureRegistry(discovery_path)
    executor = FixtureExecutor(fixtures.tool_results)

    def factory(case: CaseFile) -> Orchestrator:
        return Orchestrator(
            RecordedLLM(fixtures.decisions[case.id]),
            registry,
            executor,
            max_iterations=s.agent_max_iterations,
            timeout_seconds=s.agent_timeout_seconds,
        )

    return factory


async def amain(args: argparse.Namespace) -> int:
    settings = get_settings()
    configure_logging("WARNING")
    dataset = load_dataset(args.dataset or settings.evaluation_dataset)
    manager: McpManager | None = None
    factory: OrchestratorFactory
    try:
        if args.live:
            print(LIVE_WARNING, file=sys.stderr)
            manager = McpManager(settings)
            await manager.start()
            llm = OpenAIResponsesClient(
                settings.openai_api_key, settings.openai_model, settings.agent_timeout_seconds
            )
            live_manager = manager

            def factory(case: CaseFile) -> Orchestrator:
                return Orchestrator(
                    llm,
                    live_manager,
                    live_manager,
                    max_iterations=settings.agent_max_iterations,
                    timeout_seconds=settings.agent_timeout_seconds,
                )

            mode, model = "live", settings.openai_model
        else:
            print(DETERMINISTIC_NOTE, file=sys.stderr)
            factory = _deterministic_factory(
                dataset, Path(args.fixtures), Path(args.discovery), settings
            )
            mode, model = "deterministic", "recorded-fixtures"
        report = await run_evaluation(
            get_sessionmaker(), dataset, factory, model_name=model, mode=mode
        )
    finally:
        if manager is not None:
            await manager.stop()
        await dispose()
    print(format_report(report))
    return 0 if report.accuracy is not None and report.accuracy >= TARGET else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Tool Selection Accuracy evaluation")
    parser.add_argument("--dataset", help="dataset JSON (default: EVALUATION_DATASET)")
    parser.add_argument("--fixtures", default="evaluation/fixtures/baseline-v1-decisions.json")
    parser.add_argument("--discovery", default="evaluation/fixtures/tool-discovery.json")
    parser.add_argument(
        "--live", action="store_true", help="call OpenAI and real MCP (costs money)"
    )
    sys.exit(asyncio.run(amain(parser.parse_args())))


if __name__ == "__main__":
    main()
