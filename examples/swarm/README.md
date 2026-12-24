# Swarm example

Same three agents, but coordinated as a `Swarm` — emergent handoffs,
shared working memory, no fixed topology. The researcher is the entry
point; agents pass control to each other via Strands' built-in handoff
tools when they decide their part is done.

Use this pattern when:

- You don't know the right execution order in advance
- Agents need to inspect each other's progress and react
- The problem genuinely benefits from collective intelligence

Run:

```bash
docker compose run --rm agent python examples/swarm/research_swarm.py
```

## Limiting a run

`MAX_TURNS` and `MAX_TOTAL_TOKENS` at the top of `research_swarm.py` cap the whole run,
not each agent. Change them there. They are passed as `limits=` when the swarm
is called; remove a key to drop that limit.

Limits are checked before each model call, so the last call can go a little
over the token limit. When one is reached the swarm returns
`Status.FAILED`, and the example prints which limit it was instead of a report.

`max_handoffs`, `max_iterations` and `execution_timeout` still apply. They cap
handoffs, agent runs and time, not model calls or tokens.
