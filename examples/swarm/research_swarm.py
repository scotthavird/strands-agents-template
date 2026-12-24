#!/usr/bin/env python
"""Swarm variant of the research → analysis → report pipeline.

Same three agents, but coordinated through Strands' Swarm — they hand off
to one another via built-in handoff tools and share working memory. Use
this when you want emergent coordination instead of a fixed topology.

Run inside the container:

    docker compose run --rm agent python examples/swarm/research_swarm.py
"""
from __future__ import annotations

import sys

from strands.multiagent import MultiAgentResult, Swarm
from strands.multiagent.base import Status

from strands_template.agents import build_agents
from strands_template.observability import ConsoleHookProvider

# Caps for the whole run, shared by all three agents. A normal run stays well below them.
MAX_TURNS = 60  # one turn is one model call plus the tools it asks for
MAX_TOTAL_TOKENS = 1_000_000  # input + output tokens across every model call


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

    swarm = Swarm(
        [researcher, analyst, editor],
        entry_point=researcher,  # type: ignore[call-arg]  # accepted by runtime; type stubs lag
        max_handoffs=10,
        max_iterations=20,
        execution_timeout=600.0,
    )
    result = swarm(
        f"Research, analyse, and produce a report on: {topic}",
        limits={"turns": MAX_TURNS, "total_tokens": MAX_TOTAL_TOKENS},
    )
    print("\n— swarm status —", getattr(result, "status", "unknown"))
    if result.status == Status.FAILED:
        _explain_stop(result)
        return
    print(str(result)[:600])


if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv) > 1 else "OpenCV"
    main(topic)
