# Graph example

Same three agents, wired with `GraphBuilder` as a deterministic directed
graph. Output from each node feeds the next; conditional edges only
traverse when their predicate returns True.

Use this pattern when you want:

- Explicit dependencies between agents
- Conditional routing (e.g. skip the editor on weak analyses)
- A nested multi-agent structure (a node can itself be a Swarm or sub-Graph)

Run:

```bash
docker compose run --rm agent python examples/graph/research_graph.py
```

## Limiting a run

`MAX_TURNS` and `MAX_TOTAL_TOKENS` at the top of `research_graph.py` cap the whole run,
not each agent. Change them there. They are passed as `limits=` when the graph
is called; remove a key to drop that limit.

Limits are checked before each model call, so the last call can go a little
over the token limit. When one is reached the graph returns
`Status.FAILED`, and the example prints which limit it was instead of a report.
