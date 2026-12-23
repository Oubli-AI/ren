---
name: swarm
description: How to design a swarm, a team whose agents hand the work to each other. Load it before you call `swarm` or put a swarm in a graph.
allowed-tools: graph swarm
metadata:
  source: https://strandsagents.com/docs/user-guide/sdk/multi-agent/swarm/
---

# Designing a swarm

In a swarm, the agents decide who works next. One agent works at a time. When it needs someone else, it calls `handoff_to_agent` and is done, until someone hands the work back.

## When to use one

- You can't draw the order ahead of time, because each finding decides the next step: an investigation, a debate, open-ended research, a build that goes between designer, maker and reviewer.
- Not when you know the order, or when steps can run at the same time. That is a graph.

## Run it

- When the whole team is one swarm, call `swarm` with its agents.
- When it is part of a larger team, put it in the `graph` as a formation of kind `swarm`. Its steps are its agents, and it has no connections.
- To place it in another formation, give that formation a step whose `formation` is the swarm's name. Connect that step like any other.
- A swarm's steps are agents, not formations. When one of its jobs needs a team, make that team its own step in the graph, before or after the swarm.
- One swarm can feed another, and a graph can hold several side by side.

## Choose the agents

- List the agent that should start first.
- Give each a different expertise. Two agents who would do the same work are one agent.
- Write each `description` for the other agents. The name and the description are all they see when they choose who to hand to.

## Write each system prompt

Besides who the agent is and how it works, say:

- When to hand off, and to whom, by name: "When a claim has no source, hand off to source_checker."
- What to put in the handoff: the message says what is needed and why, and the context carries the findings, sources and file paths. The next agent reads the request, the message and every context handed over so far, not this agent's conversation.
- That an agent the work comes back to starts fresh. It reads the same things, not what it did before, so long work belongs in a file that the message names.
- What only this agent may decide.

## Say how it ends

The swarm ends when an agent answers without handing off. Name the agent that finishes, what must be true before it does, and what its answer contains. Tell every other agent to hand off instead of answering.

What comes after the swarm, you or the next step of a graph, reads the last answer of every agent that worked, not only the final one.

A swarm stops after 20 agent turns, finished or not. In a graph, the steps that wait for it then don't run. Use few agents, and hand off only for something the agent can't do itself.
