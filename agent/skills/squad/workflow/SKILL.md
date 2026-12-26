---
name: workflow
description: Strands' own guidance on workflows, teams that run from start to end in the order you connect them, and on the tool that runs one. Load it before you call `workflow` or give it to an agent.
allowed-tools: workflow graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/multi-agent/workflow/
---

# Workflow

Every quoted line is from the Strands docs, word for word.

## When to use one

From [Build a sequential workflow](https://strandsagents.com/docs/user-guide/sdk/multi-agent/workflow/):

> Use a workflow when you know which steps should run and in what order.

From [Choose a multi-agent pattern](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/):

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

## The tool

From [Build a sequential workflow](https://strandsagents.com/docs/user-guide/sdk/multi-agent/workflow/), "Let an agent construct the workflow":

> The model supplies nodes and dependency edges; the tool creates the agents, runs independent nodes in parallel, and passes upstream outputs to downstream nodes.
>
> The tool accepts acyclic graphs.

From [Graph tool](https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/graph/):

> The model supplies a task, a list of nodes (each with a unique name and its own instructions), and edges that order them. Nodes with no upstream nodes start in parallel, and each node receives its upstream outputs.

## Shapes

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/), "Common Graph Topologies":

**Sequential Pipeline**

> A sequential pipeline of four nodes in a row: researcher (research), then analyst (analysis), then reviewer (review), then report writer (report). Each node runs after the one before it and receives its output.

**Parallel Processing with Aggregation**

> The coordinator node (coordinator) has edges to three worker nodes (worker1, worker2, worker3), which run in parallel. Each worker has an edge to the aggregator node (aggregator), which combines their results.
