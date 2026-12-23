import json

import pytest

from app.agent.llm import LLMResponse
from app.agent.orchestrator import ChatTurn, Orchestrator
from app.agent.tool_registry import ToolOutcome
from app.errors import AppError, ErrorCode
from tests.unit.helpers import FakeExecutor, FakeRegistry, ScriptedLLM, call, make_tools

pytestmark = pytest.mark.unit


def build(llm: ScriptedLLM, executor: FakeExecutor, **kw: object) -> Orchestrator:
    registry = FakeRegistry(make_tools(), kw.pop("unavailable", None))  # type: ignore[arg-type]
    return Orchestrator(
        llm,
        registry,
        executor,
        max_iterations=int(kw.pop("max_iterations", 5)),  # type: ignore[call-overload]
        timeout_seconds=float(kw.pop("timeout", 5)),  # type: ignore[arg-type]
    )


async def test_general_question_uses_no_tools() -> None:
    llm = ScriptedLLM(LLMResponse("r1", "MCP is a protocol."))
    executor = FakeExecutor()
    result = await build(llm, executor).run([], "What is MCP?")
    assert result.content == "MCP is a protocol."
    assert result.tool_calls == [] and executor.executed == []
    assert len(llm.requests) == 1


async def test_history_and_tools_are_sent_to_the_model() -> None:
    llm = ScriptedLLM(LLMResponse("r1", "ok"))
    history = [ChatTurn("user", "hi"), ChatTurn("assistant", "hello")]
    await build(llm, FakeExecutor()).run(history, "again")
    sent = llm.requests[0]
    assert [i["role"] for i in sent["input"]] == ["user", "assistant", "user"]
    assert {t["name"] for t in sent["tools"]} == {"weather__get_forecast", "news__search_news"}


async def test_function_output_uses_matching_call_id_and_previous_response() -> None:
    llm = ScriptedLLM(
        LLMResponse(
            "r1", "", [call("call_A", "weather__get_forecast", {"latitude": 1, "longitude": 2})]
        ),
        LLMResponse("r2", "It is sunny."),
    )
    executor = FakeExecutor({"weather__get_forecast": ToolOutcome("success", {"temp": 20}, 7)})
    result = await build(llm, executor).run([], "weather?")
    second = llm.requests[1]
    assert second["previous"] == "r1"
    (item,) = second["input"]
    assert item["type"] == "function_call_output" and item["call_id"] == "call_A"
    assert json.loads(item["output"]) == {"status": "success", "data": {"temp": 20}}
    assert executor.executed == [("weather__get_forecast", {"latitude": 1, "longitude": 2})]
    assert result.content == "It is sunny." and result.iterations == 2
    assert [(c.server, c.tool, c.status) for c in result.tool_calls] == [
        ("weather", "get_forecast", "success")
    ]
    assert result.sources[0]["name"] == "Open-Meteo"


async def test_independent_calls_run_concurrently() -> None:
    llm = ScriptedLLM(
        LLMResponse(
            "r1",
            "",
            [
                call("c1", "weather__get_forecast", {"latitude": 1, "longitude": 2}),
                call("c2", "news__search_news", {"query": "x"}),
            ],
        ),
        LLMResponse("r2", "done"),
    )
    executor = FakeExecutor(delay=0.05)
    result = await build(llm, executor).run([], "both")
    assert executor.max_running == 2
    outputs = [i["call_id"] for i in llm.requests[1]["input"]]
    assert outputs == ["c1", "c2"]
    assert {c.server for c in result.tool_calls} == {"weather", "news"}


async def test_unknown_tool_fails_closed() -> None:
    llm = ScriptedLLM(
        LLMResponse("r1", "", [call("c1", "shell__rm", {"path": "/"})]), LLMResponse("r2", "sorry")
    )
    executor = FakeExecutor()
    result = await build(llm, executor).run([], "do it")
    assert executor.executed == [] and result.tool_calls == []
    assert json.loads(llm.requests[1]["input"][0]["output"])["status"] == "error"


@pytest.mark.parametrize("bad_args", ["not json", {"latitude": "x", "longitude": 1}, {}])
async def test_invalid_arguments_are_rejected_before_execution(bad_args: object) -> None:
    llm = ScriptedLLM(
        LLMResponse("r1", "", [call("c1", "weather__get_forecast", bad_args)]),  # type: ignore[arg-type]
        LLMResponse("r2", "could not"),
    )
    executor = FakeExecutor()
    result = await build(llm, executor).run([], "weather")
    assert executor.executed == []
    assert [c.status for c in result.tool_calls] == ["error"]
    output = json.loads(llm.requests[1]["input"][0]["output"])
    assert output["status"] == "error" and output["error"]


async def test_partial_failure_is_reported_to_model_and_recorded() -> None:
    llm = ScriptedLLM(
        LLMResponse(
            "r1",
            "",
            [
                call("c1", "weather__get_forecast", {"latitude": 1, "longitude": 2}),
                call("c2", "news__search_news", {"query": "x"}),
            ],
        ),
        LLMResponse("r2", "Weather yes, news unavailable."),
    )
    executor = FakeExecutor(
        {
            "news__search_news": ToolOutcome("timeout", None, 20000, "The tool call timed out."),
            "weather__get_forecast": ToolOutcome("success", {"t": 1}, 3),
        }
    )
    result = await build(llm, executor).run([], "both")
    statuses = {c.tool: c.status for c in result.tool_calls}
    assert statuses == {"get_forecast": "success", "search_news": "timeout"}
    outputs = {i["call_id"]: json.loads(i["output"]) for i in llm.requests[1]["input"]}
    assert outputs["c2"] == {"status": "timeout", "error": "The tool call timed out."}
    assert [s["name"] for s in result.sources] == ["Open-Meteo"]  # no source for the failed call


async def test_iteration_limit() -> None:
    looping = [
        LLMResponse(f"r{i}", "", [call(f"c{i}", "news__search_news", {"query": "x"})])
        for i in range(3)
    ]
    with pytest.raises(AppError) as info:
        await build(ScriptedLLM(*looping), FakeExecutor(), max_iterations=3).run([], "loop")
    assert info.value.code is ErrorCode.AGENT_ITERATION_LIMIT


async def test_overall_timeout() -> None:
    llm = ScriptedLLM(
        LLMResponse("r1", "", [call("c1", "news__search_news", {"query": "x"})]),
        LLMResponse("r2", "late"),
    )
    with pytest.raises(AppError) as info:
        await build(llm, FakeExecutor(delay=1), timeout=0.05).run([], "slow")
    assert info.value.code is ErrorCode.REQUEST_TIMEOUT


async def test_unavailable_provider_is_named_in_instructions() -> None:
    llm = ScriptedLLM(LLMResponse("r1", "News is unavailable."))
    await build(llm, FakeExecutor(), unavailable=["news"]).run([], "news?")
    assert "currently unavailable: news" in llm.requests[0]["instructions"]


async def test_empty_final_answer_is_an_error() -> None:
    with pytest.raises(AppError) as info:
        await build(ScriptedLLM(LLMResponse("r1", "  ")), FakeExecutor()).run([], "hi")
    assert info.value.code is ErrorCode.INTERNAL_ERROR


async def test_interface_language_is_added_to_the_instructions() -> None:
    llm = ScriptedLLM(LLMResponse("r1", "Привет"))
    await build(llm, FakeExecutor()).run([], "hi", "ru")
    assert "Russian" in llm.requests[0]["instructions"]
    llm = ScriptedLLM(LLMResponse("r1", "hi"))
    await build(llm, FakeExecutor()).run([], "hi")
    assert "The user's interface language is" not in llm.requests[0]["instructions"]
