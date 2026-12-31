"""Run the real pipeline and chat REPL against a scripted model — no API key, no network.

These drive the actual Strands event loop, so an upstream change to agent
calls, structured output, hooks or sessions fails here.
"""
from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

import pytest
from strands.context_manager import ContextManager
from strands.models import Model

from strands_template import agents, main, workflow

_EXAMPLES = sorted((Path(__file__).parents[1] / "examples").rglob("*.py"))

_REPORT = "# Report\n\n" + "".join(f"## Section {i}\n{'Some detail. ' * 40}\n\n" for i in range(3))
_ANALYSIS = {
    "topic": "OpenCV",
    "summary": "A summary.",
    "key_findings": [{"claim": f"claim {i}", "evidence": "evidence"} for i in range(3)],
}


class ScriptedModel(Model):
    """Fills in the structured-output tool when it is offered, otherwise replies with a report."""

    def __init__(self):
        self.seen: list = []
        self.reply = _REPORT
        self.handoff_to = None  # in a swarm, the agent to hand off to on the first call

    def update_config(self, **model_config):
        pass

    def get_config(self):
        return {"model_id": "scripted"}

    async def structured_output(self, output_model, prompt, system_prompt=None, **kwargs):
        raise NotImplementedError("the template uses structured_output_model instead")
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.seen.append([m["content"][0].get("text") for m in messages])
        if self.handoff_to and len(self.seen) == 1 and any(s["name"] == "handoff_to_agent" for s in tool_specs or []):
            handoff = {"agent_name": self.handoff_to, "message": "Your turn."}
            yield {"messageStart": {"role": "assistant"}}
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": "h1", "name": "handoff_to_agent"}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(handoff)}}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
            return
        wants_analysis = any(spec["name"] == "AnalysisReport" for spec in tool_specs or [])
        yield {"messageStart": {"role": "assistant"}}
        if wants_analysis:
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": "t1", "name": "AnalysisReport"}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(_ANALYSIS)}}}}
        else:
            yield {"contentBlockDelta": {"delta": {"text": self.reply if len(self.seen) > 1 else _REPORT}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "tool_use" if wants_analysis else "end_turn"}}


@pytest.fixture
def model(monkeypatch):
    scripted = ScriptedModel()
    monkeypatch.setattr(agents, "_build_model", lambda role: scripted)
    return scripted


def test_workflow_runs_end_to_end(model, monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)

    assert workflow.run_workflow("OpenCV") == _REPORT
    assert (tmp_path / "report.md").read_text() == _REPORT
    assert '"claim": "claim 0"' in model.seen[-1][0], "the editor should receive the analyst's report"
    assert "✓  AnalysisReport" in capsys.readouterr().out, "ConsoleHookProvider should log tool calls"


def test_console_script_exits_successfully(model, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["strands-template", "OpenCV"])

    # The installed command is `sys.exit(run())`, so any return value but None or 0 is a failure.
    with pytest.raises(SystemExit) as stopped:
        sys.exit(main.run())
    assert not stopped.value.code


@pytest.fixture
def chat(model, monkeypatch, tmp_path):
    """Run the chat REPL for one line of input, then quit. Each call is a fresh start of the same session."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["strands-chat", "my-session"])

    def run(line):
        lines = iter([line])

        def fake_input(_prompt):
            try:
                return next(lines)
            except StopIteration:
                raise EOFError from None

        monkeypatch.setattr("builtins.input", fake_input)
        main.chat()

    return run


def test_chat_session_survives_a_restart(model, chat):
    chat("first message")
    chat("second message")
    assert model.seen[-1] == ["first message", _REPORT, "second message"]


def test_chat_uses_no_deprecated_strands_api(chat, monkeypatch, recwarn):
    built = []
    build_editor = agents.build_editor
    monkeypatch.setattr(agents, "build_editor", lambda **kwargs: built.append(build_editor(**kwargs)) or built[-1])

    chat("hello")

    assert isinstance(built[0].context_manager, ContextManager)
    assert [str(w.message) for w in recwarn if issubclass(w.category, DeprecationWarning)] == []


@pytest.mark.parametrize("path", _EXAMPLES, ids=lambda p: p.name)
def test_examples_import(path):
    runpy.run_path(str(path), run_name="imported")


@pytest.mark.parametrize("name", ["research_graph.py", "research_swarm.py"])
def test_multi_agent_examples_run(model, name, capsys):
    path = next(p for p in _EXAMPLES if p.name == name)
    runpy.run_path(str(path), run_name="imported")["main"]("OpenCV")
    assert "COMPLETED" in capsys.readouterr().out


def test_graph_skips_the_editor_on_a_thin_analysis(model, capsys):
    model.reply = "Unclear."  # from the analyst on; the research before it is still long
    path = next(p for p in _EXAMPLES if p.name == "research_graph.py")
    runpy.run_path(str(path), run_name="imported")["main"]("OpenCV")
    assert len(model.seen) == 2, "only the researcher and the analyst should run"
    assert "COMPLETED" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["research_graph.py", "research_swarm.py"])
def test_multi_agent_examples_stop_at_the_run_limit(model, name, monkeypatch, capsys):
    # Two turns: research and analysis in the graph; the researcher's handoff and closing reply in the
    # swarm. The next agent has taken none itself, so it only stops if the limit covers the whole run.
    model.handoff_to = "analyst"
    path = next(p for p in _EXAMPLES if p.name == name)
    run = runpy.run_path(str(path), run_name="imported")["main"]
    monkeypatch.setitem(run.__globals__, "MAX_TURNS", 2)

    run("OpenCV")

    assert len(model.seen) == 2
    # Agents stream their replies as they work; what matters is what follows the status line.
    out = capsys.readouterr().out.split(" status —")[1]
    assert "FAILED" in out
    assert "no finished report" in out
    stopped = "report" if name == "research_graph.py" else "analyst"
    assert f"Agent '{stopped}' stopped early (limit_turns)" in out
    assert "Used 2 of 2 turns" in out
    assert _REPORT[:20] not in out, "partial output should not be shown as a report"
