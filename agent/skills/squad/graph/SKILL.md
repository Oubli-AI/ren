---
name: graph
description: Strands' own guidance on graphs, nested teams, branches and loops, and how the `graph` tool takes them. Load it before you call `graph`.
allowed-tools: graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/
---

# Graph

Every quoted line is from the Strands docs, word for word. The last section says how the `graph` tool takes it.

## When to use one

From [Choose a multi-agent pattern](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/):

> Most tasks do not. A single agent with the right tools is simpler to build, cheaper to run, and easier to debug than any multi-agent setup. Reach for a second agent only when one of these is true:
>
> - **One prompt is doing too much.** A single system prompt juggling research, analysis, and review tends to blur the roles and degrade each one. Splitting them into focused agents keeps each prompt sharp.
> - **You need isolated context.** A specialist should not see the orchestrator's full history, or two sub-tasks should not pollute each other's context window.
> - **You want independent iteration.** Different owners, models, or tool sets per role, tuned and tested on their own.

> When you want to own the execution path in code: a fixed sequence, parallel branches, or conditional routes and loops. Unconditional edges run every time; conditional edges let the next step depend on what the current one returned.
>
> - **Interactive support routing**: branch a conversation on user intent ("order question" vs. "address change" vs. "needs a human").
> - **Validation with a rejection path**: an agent validates data, and conditional edges that read its verdict route the data to a processing node or a rejection-handling node.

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

## Shapes

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/), "Common Graph Topologies":

**Sequential Pipeline**

> A sequential pipeline of four nodes in a row: researcher (research), then analyst (analysis), then reviewer (review), then report writer (report). Each node runs after the one before it and receives its output.

**Parallel Processing with Aggregation**

> The coordinator node (coordinator) has edges to three worker nodes (worker1, worker2, worker3), which run in parallel. Each worker has an edge to the aggregator node (aggregator), which combines their results.

**Branching Logic**

> The classifier node (classifier) has two conditional edges. If its output mentions 'technical', the graph runs the technical specialist (tech_specialist) and then the technical report (tech_report). If it mentions 'business', it runs the business specialist (business_specialist) and then the business report (business_report).

**Feedback Loop**

> The draft writer node (draft_writer) has an edge to the reviewer node (reviewer). The reviewer has two conditional edges: if the draft needs revision, it loops back to the draft writer; if it is approved, it goes on to the publisher node (publisher).

> Nodes can be revisited in cyclic patterns with proper exit conditions

## Nest teams

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/):

> You can use a Graph or Swarm as a node within another Graph

From [the swarm lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-agent-swarms/):

> The three multi-agent patterns nest: a swarm can be a node in a graph, a graph can contain agents-as-tools, and an agent-as-tool can internally run a graph. Start with the simplest pattern that fits your coordination needs and compose up from there.

## How the `graph` tool takes it

- A node is a step, and an edge is a connection. `task` is the original task. `formations` holds the outer graph and every nested one, each once, and `start` names the outer one.
- An entry point is a step that no earlier step connects to.
- A conditional edge is a connection with `when_output_contains`. It is followed when the step's result contains that text, in capitals or not.
- A loop is a connection back to an earlier step, with `when_output_contains`. While the result contains that text, nothing after the check runs. The step that gets the work back starts with a new conversation. The tool sets no limit on how many times work goes back.
- `starts_after` is `all` (the docs' "Waiting for All Dependencies") or `any` (Strands' default in Python: the step runs when any step before it completes, and again when another one does).
- To nest a team, put its name in a step's `formation`. The step after it receives the last result of every agent in it.
- `workflow` is a graph in a straight line, in the order listed, that keeps a record of every step. Its only connections send work back.
