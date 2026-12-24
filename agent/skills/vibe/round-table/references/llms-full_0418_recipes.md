
## Recipes

Inlined earlier as [Recipes](https://docs.livekit.io/reference/recipes.md).

---

### Access control

---

## Access tokens & grants

Inlined earlier as [Access tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md).

---

### Developer tools

---

## Agent Skills

## Overview

LiveKit publishes [Agent Skills](https://agentskills.io/) that teach coding agents like Claude Code, Cursor, and Codex how to build, test, ship, and improve voice agents with the LiveKit Agents SDK for Python and Node.js. The skills are open source and live in the [livekit/agent-skills](https://github.com/livekit/agent-skills) repository.

For a broader guide on setting up coding agents with LiveKit expertise, including docs search and the agent debugger, see [Coding agent support](https://docs.livekit.io/intro/coding-agents.md).

## Skills

Each skill covers one job in the development loop and hands off to the others by name, so a task loads only the skills it needs. Coding agents pick them up from what you ask for, so you don't need to invoke them by name.

| Skill | Description |
| --- | --- |
| `reading-livekit-docs` | Looks up current LiveKit facts through the Docs MCP server or `lk docs` instead of answering from memory. The other skills load it first. |
| `building-livekit-agents` | Guides agent architecture: latency, small context, handoffs and tasks, and designing for voice. |
| `debugging-livekit-agents` | Drives a multi-turn conversation with the agent running locally, using `lk agent debugger`. The default way to check a change. |
| `testing-livekit-agents` | Writes turn-level tests in the project's pytest or Vitest suite. |
| `writing-livekit-scenarios` | Creates the scenarios a simulation runs, and wires the agent to seed and grade state from them. |
| `running-livekit-simulations` | Runs [simulations](https://docs.livekit.io/testing/simulations.md) locally or in CI, and triages the failures. |
| `operating-livekit-agents` | Deploys an agent to LiveKit Cloud, rolls back, and keeps a live agent healthy: prewarming, timeouts, graceful shutdown, and SDK upgrades. |
| `writing-livekit-evals` | Writes and updates [evals](https://docs.livekit.io/testing/evals.md) that score production sessions, and sets up intent and outcome labels. |
| `reviewing-livekit-eval-results` | Reads eval results, traces failures to the agent code, checks that a fix worked after deploy, and audits which evals to fix or retire. |
| `improving-livekit-agents` | Runs the [improvement loop](https://docs.livekit.io/testing/evals/improve.md#automate-the-loop) on a schedule. Each run fixes one failure pattern, proves the fix with simulations, and opens a pull request without merging or deploying. |

The skills send the agent to the docs for API details rather than restating them, so they work best alongside the [Docs MCP server](https://docs.livekit.io/reference/developer-tools/docs-mcp.md) or [`lk docs`](https://docs.livekit.io/reference/developer-tools/livekit-cli/docs.md). The Claude Code plugin sets up the Docs MCP server for you.

## Installation

Choose one install method per coding agent. Installing the same skills twice, for example as a Claude Code plugin and with `lk skills`, loads both copies, so every skill competes with itself.

**LiveKit CLI**:

Install the skills and the Docs MCP server with the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli) `v2.19.0` or later:

```shell
lk skills install

```

Run it in your project directory, or add `--global` to install for all projects. For more options, see [Skills installation](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills.md).

---

**Claude Code**:

Install the LiveKit plugin. It includes the skills and the Docs MCP server.

```shell
/plugin marketplace add livekit/agent-skills
/plugin install livekit@livekit

```

Plugin skills are namespaced. To invoke one manually, use `/livekit:building-livekit-agents` rather than `/building-livekit-agents`.

To receive skill updates automatically, turn on auto-update for the `livekit` marketplace in `/plugin`, under **Marketplaces**. Otherwise, run `/plugin marketplace update livekit` to update.

---

**npx skills**:

Install the skills with the [skills CLI](https://skills.sh/), which supports most coding agents:

```shell
npx skills add livekit/agent-skills

```

You can also install from the [discovery index](#discovery-index) with `npx skills add https://livekit.com`. To update, run `npx skills update`.

To install by hand, copy the skill directories you want from [`skills/`](https://github.com/livekit/agent-skills/tree/main/skills) into your coding agent's skills directory. For example, `.claude/skills/` in a project for Claude Code, or `.agents/skills/` for agents that read the shared directory.

## Updates

The skills track the `main` branch of livekit/agent-skills, so every merged change is a release. To update, run `lk skills update` or `npx skills update`. The Claude Code plugin updates with its marketplace.

If you installed the earlier `livekit-agents` or `livekit-simulations` skills, delete them and install the current skills.

Earlier versions of the starter projects bundled copies of the skills. To replace them with installs that `lk skills update` can update, run `lk skills install`.

## Discovery index

LiveKit also publishes the skills at `https://livekit.com` in the [Agent Skills discovery](https://agentskills.io/) format, so any tool that supports the standard can list and install them from there. The index includes a SHA-256 digest of each skill and updates whenever the skills change.

---

#### LiveKit CLI

---

## Overview

Inlined earlier as [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md).
