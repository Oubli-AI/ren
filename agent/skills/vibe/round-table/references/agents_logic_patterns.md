LiveKit docs › Build Agents › Logic & Structure › Patterns › Overview

---

# Design patterns

> Recurring ways to arrange agents, tasks, and tools in a voice AI app.

## Overview

A pattern describes how to arrange agents, tasks, and tools to solve a class of problem. The topics in this section document patterns that need more than one construct working together, with complete examples you can adapt.

Patterns aren't mutually exclusive. A single app often combines several, and different phases of one conversation can use different patterns.

## Choosing a pattern

Both patterns in this section delegate work. They differ in whether the conversation waits for the result.

| Pattern | Conversation flow | Use cases |
| --- | --- | --- |
| [Supervisor](https://docs.livekit.io/agents/logic/patterns/supervisor.md) | Waits. A specialist task takes temporary control and returns a typed result before the conversation continues. | Data collection, verification, and other discrete operations with a structured result. |
| [Subagent delegation](https://docs.livekit.io/agents/logic/patterns/subagent-delegation.md) | Continues. A slower model works in the background and the result arrives in a later turn. | Open-ended analysis, multi-step research, and planning. |

For a comparison across every structural construct, including handoffs and task groups, see the table in [Workflows](https://docs.livekit.io/agents/logic/workflows.md#choosing).

## Additional patterns

The LiveKit blog covers additional patterns.

- **[ReAct pattern](https://livekit.com/blog/react-pattern-voice-agents)**: Interleave reasoning and action in a single agent loop.

- **[Human-in-the-loop](https://livekit.com/blog/human-in-the-loop-voice-agents)**: Pause an agent for human approval before it continues.

---

This document was rendered at 2026-12-24T14:31:35.561Z.
For the latest version of this document, see [https://docs.livekit.io/agents/logic/patterns.md](https://docs.livekit.io/agents/logic/patterns.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).