---
name: graph
description: How to design a graph, a team whose steps run in the order you connect them, with teams nested inside it. Load it before you call `graph`.
allowed-tools: graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/
---

# Designing a graph

In a graph, you decide the order. Each step runs when the steps connected to it are done, and reads their results. Steps that don't wait for each other run at the same time.

## When to use one

- You can draw the work before it starts: what comes first, what can happen side by side, what needs what.
- Not when each finding decides who works next. That is a swarm, which can be one step of a graph.

## Run it

Call `graph` once with the whole design:

- `formations` lists every team, the outer one and each nested one, once.
- `start` names the outer one.
- `task` is the user's request with what you learned from them. Every step reads it.

Every formation and every step in the design needs its own name.

## Connect the steps

- Connect a step to each step whose result it needs, and to no other. A connection it doesn't need only makes it wait.
- A step with nothing before it starts right away.
- A step reads the task and the results of the steps connected to it. It doesn't see results from further back, so connect those too when it needs them.
- Long material goes in a file in the workspace. The result says what the file holds and where it is.

Common shapes:

- **A line.** Research, then analysis, then writing.
- **Side by side, then together.** Several agents each take one part, and one agent brings the parts together.
- **A branch.** One step decides, and `when_output_contains` on each connection picks what runs next.
- **A loop.** A check sends work back until it passes.

## Branches

- `when_output_contains` looks for the text anywhere in the step's result, in capitals or not. Choose words that can't turn up by accident: "PASS" is also in "did not pass", so use something like "ROUTE_LEGAL".
- Tell the deciding agent, in its system prompt, the exact words for each case and to write only the one that applies. If its result has none of them, nothing after it runs.
- When branches meet again, set `starts_after` to `any` on the step where they meet. With `all`, it would wait for the branch that never ran. Everywhere else keep `all`: with `any`, the step runs again each time another of them finishes.

## Loops

- Connect the check back to the step that fixes the work, with the words that send it back, such as "SEND_BACK". Whatever comes after the check waits until its result no longer contains them, so the connection onward needs no words of its own.
- The step that gets the work back starts fresh. It reads the task, the check's result and the steps connected to it, but not what it wrote before. Have it save its work to a file, and have the check name that file and say exactly what to change.
- When the work that goes back takes more than one step, nest those steps as one graph and send the work back to that. A step keeps its old result until it runs again, so in a flat graph a later step can start on a result from the round before.
- Nothing limits how many times work goes back. Give the check a clear standard, have it send back only what fails that standard, and tell it what to do when something can't be fixed: pass the work on and say what is still open.
- Give the check to a different agent from the one that did the work.

## Nest teams

A step can be a team instead of an agent. Add the team to `formations` and put its name in the step's `formation`. Connect that step like any other. Its first agents read the task and the results of the steps connected to it, and the step after it reads the last result of every agent in it, not only the final one. A nested team can hold teams of its own, as deep as the work needs.

- **graph**: a part of the work with its own order, such as one chapter that is researched, written and checked.
- **swarm**: a part whose agents should decide who works next. Load the swarm skill to design it.
- **workflow**: a part where every step must happen in the order listed, with nothing skipped and a record kept. It needs no connections except the ones that send work back.

Each nested team belongs to exactly one step.

Steps run in rounds: the next steps start when every step now running is done. When one line of work is quick and another is slow, nest each line as its own graph, so that neither waits for the other between steps.

## Before you run it

- Follow each result from the first step to the last. Does every step get what it needs, and is every result used?
- Is there a step for every output the user chose?
- Could two steps be one agent, or could two steps that wait for each other run at the same time?
