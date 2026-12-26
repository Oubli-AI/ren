---
name: graph
description: Strands' own guidance on graphs, whose steps can be agents or whole teams, with conditional edges and feedback loops. Load it before you call `graph` or give it to an agent.
allowed-tools: workflow graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/
---

# Graph

Every quoted line is from the Strands docs, word for word.

## When to use one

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

## Conditional edges

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/):

> You can add conditional logic to edges to create dynamic workflows

> ```python
> # Check if research result contains success indicator
> result_text = str(research_node.result)
> return "successful" in result_text.lower()
> ```

## Waiting for all dependencies

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/):

> In Python, the default behavior is OR semantics: a target node fires when **any** incoming edge's source completes. Use conditional edges to explicitly wait for all dependencies.

> Z will only execute when A AND B AND C have all completed

## Shapes

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/), "Common Graph Topologies":

**Sequential Pipeline**

> A sequential pipeline of four nodes in a row: researcher (research), then analyst (analysis), then reviewer (review), then report writer (report). Each node runs after the one before it and receives its output.

**Parallel Processing with Aggregation**

> The coordinator node (coordinator) has edges to three worker nodes (worker1, worker2, worker3), which run in parallel. Each worker has an edge to the aggregator node (aggregator), which combines their results.

**Branching Logic**

> The classifier node (classifier) has two conditional edges. If its output mentions 'technical', the graph runs the technical specialist (tech_specialist) and then the technical report (tech_report). If it mentions 'business', it runs the business specialist (business_specialist) and then the business report (business_report).

**Feedback Loop**

> The draft writer node (draft_writer) has an edge to the reviewer node (reviewer). The reviewer has two conditional edges: if the draft needs revision, it loops back to the draft writer; if it is approved, it goes on to the publisher node (publisher). The draft writer is the entry point, set explicitly because the loop gives every node an incoming edge. Execution limits stop the loop if the draft is never approved.

> Nodes can be revisited in cyclic patterns with proper exit conditions

From [the graph lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-graph-workflows/):

> If you build a cycle, set `set_max_node_executions` so it can't loop forever.

## Teams inside teams

From [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/), "Nested Multi-Agent Patterns":

> You can use a Graph or Swarm as a node within another Graph

> ```python
> # Create a graph with the swarm as a node
> builder = GraphBuilder()
> builder.add_node(research_swarm, "research_team")
> builder.add_node(analyst, "analysis")
> builder.add_edge("research_team", "analysis")
> ```

From [the swarm lesson](https://strandsagents.com/docs/learning/multi-agent-patterns-agent-swarms/):

> The three multi-agent patterns nest: a swarm can be a node in a graph, a graph can contain agents-as-tools, and an agent-as-tool can internally run a graph. Start with the simplest pattern that fits your coordination needs and compose up from there.
