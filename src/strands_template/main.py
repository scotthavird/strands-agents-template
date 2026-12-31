#!/usr/bin/env python
"""Entry points for the Strands template.

Usage (inside the container — `docker compose run --rm agent ...`):

    python -m strands_template.main                # default topic = "OpenCV"
    python -m strands_template.main "Edge AI in 2026"
    strands-template "Edge AI in 2026"             # via the [project.scripts] entry
    strands-chat                                   # interactive REPL with the editor
    strands-replay <session-id>                    # restore a saved chat session

Don't add business logic here — that belongs in `workflow.py` (the sequential
pipeline) or in `examples/{graph,swarm,mcp}/` (the alternative topologies).
"""
from __future__ import annotations

import logging
import sys

from strands_template.observability import enable_otel
from strands_template.workflow import run_workflow

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

enable_otel()


def run() -> None:
    """Run the sequential workflow. Topic from argv[1] (default 'OpenCV')."""
    topic = sys.argv[1] if len(sys.argv) > 1 else "OpenCV"
    logger.info("kickoff topic: %s", topic)
    run_workflow(topic)  # not returned: the console script would treat the text as a failure


def chat() -> None:
    """Interactive REPL with the editor agent + automatic context management + file-backed sessions."""
    from strands.session import SnapshotSessionManager
    from strands.storage import LocalFileStorage

    from strands_template.agents import build_editor

    session_id = sys.argv[1] if len(sys.argv) > 1 else "default"
    session_manager = SnapshotSessionManager(session_id, storage=LocalFileStorage(".sessions"))

    # Both must be passed at construction: that is when Strands restores the session and hooks up saving.
    # "auto" summarizes older messages, with an extra model call, once the context window is nearly full.
    editor = build_editor(session_manager=session_manager, context_manager="auto")

    print(f"strands-chat — session_id={session_id} (Ctrl-D to exit)")
    while True:
        try:
            user = input("\nyou> ").strip()
        except EOFError:
            print()
            return
        if not user:
            continue
        result = editor(user)
        print(f"\neditor> {result}")


def replay() -> None:
    """Restore a chat session by id and continue. Same flag pattern as crewAI's replay."""
    if len(sys.argv) < 2:
        print("usage: strands-replay <session-id>", file=sys.stderr)
        sys.exit(2)
    chat()


if __name__ == "__main__":
    run()
