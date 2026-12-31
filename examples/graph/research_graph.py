#!/usr/bin/env python
"""Graph variant of the research → analysis → report pipeline.

Same three agents as the sequential workflow, wired through `GraphBuilder`.
Demonstrates a conditional edge: the editor node only runs if the analyst
wrote a substantial analysis.

Run inside the container:

    docker compose run --rm agent python examples/graph/research_graph.py
"""
from __future__ import annotations

import sys

from strands.multiagent import GraphBuilder, MultiAgentResult
from strands.multiagent.base import Status
from strands.multiagent.graph import GraphState

from strands_template.agents import build_agents
from strands_template.observability import ConsoleHookProvider

# Caps for the whole run, shared by all three agents. A normal run stays well below them.
MAX_TURNS = 60  # one turn is one model call plus the tools it asks for
MAX_TOTAL_TOKENS = 1_000_000  # input + output tokens across every model call


def _analysis_is_strong(state: GraphState) -> bool:
    """Conditional edge predicate: only run the editor on substantial output."""
    return len(str(state.results["analysis"])) > 400


def _explain_stop(result: MultiAgentResult) -> None:
    """Say why the run stopped, instead of showing partial output as a report."""
    print("The run stopped early, so there is no finished report.")
    for node in result.results.values():
        if node.status == Status.FAILED:
            print(f"Reason: {node.result}")
    usage = result.invocation_context.usage
    print(f"Used {usage['turns_taken']} of {MAX_TURNS} turns and {usage['totalTokens']:,} of {MAX_TOTAL_TOKENS:,} tokens.")
    print("If a limit stopped it, raise MAX_TURNS or MAX_TOTAL_TOKENS at the top of this file.")


def main(topic: str) -> None:
    researcher, analyst, editor = build_agents(hooks=[ConsoleHookProvider()])

    builder = GraphBuilder()
    builder.add_node(researcher, "research")
    builder.add_node(analyst, "analysis")
    builder.add_node(editor, "report")
    builder.add_edge("research", "analysis")
    builder.add_edge("analysis", "report", condition=_analysis_is_strong)
    builder.set_entry_point("research")

    graph = builder.build()
    result = graph(
        f"Research, analyse, and report on: {topic}",
        limits={"turns": MAX_TURNS, "total_tokens": MAX_TOTAL_TOKENS},
    )
    print("\n— graph status —", getattr(result, "status", "unknown"))
    if result.status == Status.FAILED:
        _explain_stop(result)
        return
    print(str(result)[:600])


if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv) > 1 else "OpenCV"
    main(topic)
