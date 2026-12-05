"""Part 44: a timed-out engine call still records the tool calls made before the deadline.

The engine's timeout path returns no final result, so ``result["toolCalls"]`` is
empty. The live ``on_progress`` records are the only surviving evidence; this
test pins the fold that turns them into durable ``agent_tool_calls`` rows.
"""

from harness_orchestrator.run_metering import tool_calls_from_progress

from .test_execution_support import env as env  # noqa: F401 - shared fixture


def test_progress_records_fold_into_engine_tool_calls():
    records = [
        {"phase": "call", "callId": "c1", "name": "bash", "arguments": '{"command": "pytest -q"}'},
        {"phase": "result", "callId": "c1", "ok": True, "output": "1 passed"},
        {"phase": "call", "callId": "c2", "name": "bash", "arguments": '{"command": "npm test"}'},
        {"phase": "call", "callId": "c3", "name": "edit", "arguments": "{}"},
    ]
    assert tool_calls_from_progress(records) == [
        {"callId": "c1", "tool": "bash", "target": "pytest -q", "outcome": "ok"},
        {"callId": "c2", "tool": "bash", "target": "npm test", "outcome": "error"},
        {"callId": "c3", "tool": "edit", "target": "", "outcome": "error"},
    ]


def test_progress_fold_ignores_junk_and_dedupes_by_call_id():
    assert tool_calls_from_progress(None) == []
    assert tool_calls_from_progress([None, {"phase": "result", "callId": "x", "ok": True}]) == []
    records = [
        {"phase": "call", "callId": "x", "name": "bash", "arguments": '{"command":"a"}'},
        {"phase": "call", "callId": "x", "name": "bash", "arguments": '{"command":"a"}'},
        {"phase": "result", "callId": "x", "ok": False},
    ]
    assert tool_calls_from_progress(records) == [
        {"callId": "x", "tool": "bash", "target": "a", "outcome": "error"}
    ]


async def test_timeout_engine_still_records_streamed_tool_calls(env):
    from harness_orchestrator.engine_runtime import EngineRunTimeout

    from .test_execution_support import MIGRATIONS, statements

    for name in ("0043_control.sql", "0044_agents.sql"):
        for stmt in statements((MIGRATIONS / name).read_text()):
            await env.x(stmt)

    class TimeoutEngine:
        def __init__(self):
            self.calls: list[str] = []

        def set_shell_policy(self, session_id, policy):
            pass

        def execute_goal(self, goal=None, session_id=None, on_progress=None):
            self.calls.append(session_id)
            if on_progress is not None:
                on_progress({"phase": "call", "callId": "tc1", "name": "bash",
                             "arguments": '{"command": "pytest -q"}'})
                on_progress({"phase": "result", "callId": "tc1", "ok": True, "output": "1 passed"})
            raise EngineRunTimeout("model-m", 0.01)

    env.svc.engine = TimeoutEngine()
    await env.new_run("r1")
    await env.start("r1")
    await env.work("r1")
    rows = await env.q("SELECT tool, target, outcome, request_id FROM agent_tool_calls"
                       " WHERE run_id = 'r1'")
    assert [tuple(r) for r in rows] == [("bash", "pytest -q", "ok", "tc1")]
