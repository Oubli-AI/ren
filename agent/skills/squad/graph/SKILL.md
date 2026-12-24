---
name: graph
description: Strands' own guidance on graphs, teams that run in the order you connect them, and on its `graph` tool. Load it before you call `graph`.
allowed-tools: graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/graph/
---

# Graph

Every quoted line is from the Strands docs, word for word.

## When to use one

From [Choose a multi-agent pattern](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/):

> Most tasks do not. A single agent with the right tools is simpler to build, cheaper to run, and easier to debug than any multi-agent setup. Reach for a second agent only when one of these is true:
>
> - **One prompt is doing too much.** A single system prompt juggling research, analysis, and review tends to blur the roles and degrade each one. Splitting them into focused agents keeps each prompt sharp.
> - **You need isolated context.** A specialist should not see the orchestrator's full history, or two sub-tasks should not pollute each other's context window.
> - **You want independent iteration.** Different owners, models, or tool sets per role, tuned and tested on their own.

From [the graph lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-graph-workflows/):

> Use them when you can draw the workflow on a whiteboard.

> **When to use**: pipelines with known structure, fan-out/fan-in, workflows that need guaranteed execution order, and processes requiring audit trails.

## How it runs

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/):

> Output from one node becomes input for dependent nodes

> **Entry point nodes** receive the original task as input

> **Dependent nodes** receive a combined input that includes:
>
> - The original task
> - Results from all dependency nodes that have completed execution

> Python executes in discrete batches, waiting for the entire batch to complete before scheduling the next set of nodes

> In Python, the default behavior is OR semantics: a target node fires when any incoming edge's source completes.

> **Dependency resolution**: Python uses OR semantics, where a node fires when any single incoming edge from the completed batch is satisfied.

## The `graph` tool

From [Graph tool](https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/graph/):

> The model supplies a task, a list of nodes (each with a unique name and its own instructions), and edges that order them. Nodes with no upstream nodes start in parallel, and each node receives its upstream outputs.

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/):

> That tool runs an acyclic graph supplied in the agent's tool call.

## Shapes

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/), "Common Graph Topologies":

**Sequential Pipeline**

> A sequential pipeline of four nodes in a row: researcher (research), then analyst (analysis), then reviewer (review), then report writer (report). Each node runs after the one before it and receives its output.

**Parallel Processing with Aggregation**

> The coordinator node (coordinator) has edges to three worker nodes (worker1, worker2, worker3), which run in parallel. Each worker has an edge to the aggregator node (aggregator), which combines their results.

## Teams inside teams

From [Graph tool](https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/graph/):

> Nodes inherit the caller's model and tools, including MCP tools, except graph tools.

From [the swarm lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-agent-swarms/):

> The three multi-agent patterns nest: a swarm can be a node in a graph, a graph can contain agents-as-tools, and an agent-as-tool can internally run a graph. Start with the simplest pattern that fits your coordination needs and compose up from there.
