---
name: swarm
description: Strands' own guidance on swarms, teams whose agents hand off to each other, and on its `swarm` tool. Load it before you call `swarm` or give it to an agent.
allowed-tools: workflow graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/swarm/
---

# Swarm

Every quoted line is from the Strands docs, word for word.

## When to use one

From [Swarm](https://strandsagents.com/docs/user-guide/sdk/multi-agent/swarm/):

> Reach for it when a task benefits from several perspectives and you want the agents, rather than a developer-defined graph, to decide who works next.

From [the swarm lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-agent-swarms/):

> This is the right fit when you can't draw the workflow ahead of time: debugging an incident, open-ended research, or any problem where the next step depends on what the last step found.

From [Choose a multi-agent pattern](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/):

> When the problem benefits from several specialized perspectives handing off to one another. A `Swarm` suits exploration, brainstorming, or synthesizing sources through collaborative handoffs.
>
> - **Incident response**: a monitoring agent detects an issue and hands off to a network specialist, who diagnoses a database problem and hands off to a DBA.
> - **Software build**: a researcher hands to an architect, to a coder, to a reviewer. The path emerges from the work.

## How it runs

From [Swarm](https://strandsagents.com/docs/user-guide/sdk/multi-agent/swarm/):

> - Agents hand off to one another autonomously, without central control.
> - Every agent reads the full task context and the knowledge earlier agents contributed.
> - Tasks distribute dynamically based on each agent's expertise.

> Any agent can hand off to any other, and each handoff carries a message and optional context. The reviewer then replies without handing off, so the swarm ends and its message becomes the final response to the user.

> Python builds a rich context string for each receiving agent that includes the original task, full node history chain, accumulated shared context, and available agent descriptions.

From [the swarm lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-agent-swarms/):

> - **Handoff is a full transfer of control**, not a function call. When `log_analyst` hands off to `deployment_reviewer`, the log analyst is done; it doesn't get the result back.
> - **Agents share accumulated context.** Each agent sees what the previous agents found, so the investigation builds on itself.
> - **Strands injects a `handoff_to_agent` tool automatically.** You don't write handoff logic; each agent's system prompt tells it when to hand off, and the model decides.

## Best practices

From [Swarm](https://strandsagents.com/docs/user-guide/sdk/multi-agent/swarm/), "Best Practices":

> - **Create specialized agents**: Define clear roles for each agent in your Swarm
> - **Use descriptive agent names**: Names should reflect the agent's specialty
> - **Include diverse expertise**: Ensure your Swarm has agents with complementary skills

## The `swarm` tool

From [Swarm tool](https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/swarm/):

> Lets your agent spin up a team of specialised sub-agents that collaborate autonomously via handoffs to solve a complex task.

From [the tool's own description](https://github.com/strands-agents/harness-sdk/blob/main/strands-py/src/strands/vended_tools/swarm/swarm.py):

> Agents get their own handoff tool and cannot start another swarm; your other tools are passed through. The `entry_point` agent (default: the first in `agents`) receives the task and starts the work. The run ends when an agent finishes without handing off.
