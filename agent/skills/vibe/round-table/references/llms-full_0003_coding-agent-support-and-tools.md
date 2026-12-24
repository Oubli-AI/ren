
## Coding agent support and tools

[Video: Keep coding agents up to date with MCP, CLI, and skills](https://www.youtube.com/watch?v=GW3s-BVxng4)

## Overview

LiveKit is built for coding agents like [Claude Code](https://claude.com/product/claude-code), [Cursor](https://www.cursor.com/), [Codex](https://openai.com/codex/), and [Gemini CLI](https://geminicli.com/). Use the resources in this guide to give them direct access to the latest docs and best practices so they build the right thing every time.

For optimal performance, your coding agent needs four types of resources:

1. **Best practices in-context.** With [Agent Skills](#agent-skills) and `AGENTS.md` files, your coding agent knows how to approach each part of building an agent, and always consults the latest documentation when building with LiveKit.
2. **Docs and code access.** With the [LiveKit CLI](#cli) or [Docs MCP server](#mcp-server), your coding agent can browse and search the LiveKit documentation and SDK code to find up-to-date information and advice.
3. **A way to try its changes.** With the [agent debugger](#agent-debugger), your coding agent can run your agent locally and hold a conversation with it, so it checks what a change does instead of guessing.
4. **Data from real sessions.** With [session data](#session-data) from the LiveKit CLI, your coding agent reads the transcripts, logs, traces, and metrics of your deployed agent's sessions, so it can find and fix problems.

## Quick start

To set up a new project with the first three:

1. Install the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli) and sign in to LiveKit Cloud:

   ```shell
   lk cloud auth

   ```
2. Create your project from a starter. When the CLI asks, choose the coding agents to install the [Agent Skills](#agent-skills) and Docs MCP server for:

   **Python**:

   ```shell
   lk agent init my-agent --template agent-starter-python

   ```

   ---

   **Node.js**:

   ```shell
   lk agent init my-agent --template agent-starter-node

   ```
3. Open the `my-agent` directory in your coding agent. The starter's `AGENTS.md` and the skills load automatically.

For an existing project, run `lk skills install` in its directory. After you deploy your agent, give your coding agent access to its [session data](#session-data). The rest of this guide covers each resource in detail.

## Agent Skills

LiveKit publishes [Agent Skills](https://agentskills.io/) that teach coding agents how to build, test, ship, and improve voice agents with the LiveKit Agents SDK. The skills cover the whole development loop, from architecture and live debugging to tests, simulations, deployment, and evals on production sessions. Your coding agent picks up the right skill from what you ask for, and each skill sends it to the docs for API details, so skills work best alongside [docs search](#docs-search).

Install the skills in your project directory:

```shell
lk skills install

```

Add `--global` to install for all projects. The skills are also available as a Claude Code plugin and through `npx skills`.

- **[Agent Skills reference](https://docs.livekit.io/reference/developer-tools/agent-skills.md)**: Every skill, install method, and the discovery index.

- **[Skills installation reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills.md)**: Options for `lk skills`.

## Docs search

Docs search is available in both the LiveKit CLI and the LiveKit Docs MCP server. Both have the exact same capabilities, so choose the one that works best for your agent. All documentation files are also available in raw Markdown and via LLMs.txt.

### LiveKit CLI

The LiveKit CLI includes a `docs` subcommand that gives any coding agent full access to LiveKit documentation from the terminal. It works with any agent that can execute shell commands. Your agent can browse the table of contents, search docs, read full pages, and search code across LiveKit repositories.

Add the following to your `AGENTS.md` to ensure your agent always consults the docs:

```markdown
LiveKit is a fast-evolving project. Always refer to the latest documentation. Run `lk docs --help` to see available commands. Key commands: `lk docs overview`, `lk docs search`, `lk docs get-page`, `lk docs code-search`, `lk docs changelog`, `lk docs pricing-info`. Run `lk docs <command> --help` before using a command for the first time. Prefer browsing (`overview`, `get-page`) over search, and `search` over `code-search`, as docs pages provide better context than raw code.

```

- **[CLI setup](https://docs.livekit.io/intro/basics/cli.md)**: Install the CLI and start searching docs.

- **[Doc command reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/docs.md)**: Full reference for the `lk docs` subcommand.

### MCP server

For coding agents that support [Model Context Protocol (MCP)](https://modelcontextprotocol.io/), LiveKit provides a free MCP server with tools for browsing and searching the docs site. The server supports the same capabilities as the CLI with deeper IDE integration.

**Cursor**:

Add this to your MCP configuration:

```json
{"livekit-docs": {"url": "https://docs.livekit.io/mcp"}}

```

Or click this button:

![Install MCP Server in Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)

---

**Claude Code**:

```shell
claude mcp add --transport http livekit-docs https://docs.livekit.io/mcp

```

The [LiveKit plugin](https://docs.livekit.io/reference/developer-tools/agent-skills.md#installation) for Claude Code includes the MCP server, so you can skip this step if you install it.

---

**VS Code**:

```shell
code --add-mcp '{"name":"livekit-docs","type":"http","url":"https://docs.livekit.io/mcp"}'

```

---

**Codex**:

```shell
codex mcp add --url https://docs.livekit.io/mcp livekit-docs

```

Add the following to your `AGENTS.md` to ensure your agent always consults the docs:

```markdown
LiveKit is a fast-evolving project. Always refer to the latest documentation. LiveKit provides an MCP server at `https://docs.livekit.io/mcp` with tools for browsing and searching docs. Key tools: `get_docs_overview`, `get_pages`, `docs_search`, `code_search`, `get_changelog`, `get_pricing_info`. Prefer browsing (`get_docs_overview`, `get_pages`) over search, and `docs_search` over `code_search`, as docs pages provide better context than raw code.

```

- **[Docs MCP server reference](https://docs.livekit.io/reference/developer-tools/docs-mcp.md)**: Full reference for the LiveKit Docs MCP server.

### Markdown docs and LLMs.txt

Each page on the LiveKit docs site is available in Markdown format, which is useful for pasting into AI assistants when MCP and the CLI aren't available.

To access the Markdown version of any page, append `.md` to the end of the URL or add `text/markdown` to your `Accept header`. For example, this page is available at [https://docs.livekit.io/intro/coding-agents.md](https://docs.livekit.io/intro/coding-agents.md). You can also use the "Copy page" button on the top right of any docs page.

An index of the docs site is available at [https://docs.livekit.io/llms.txt](https://docs.livekit.io/llms.txt). It links to a separate index for each documentation section, and each section index lists every page in that section with a brief description. To get a section index directly, append `/llms.txt` to one of those section URLs, for example [https://docs.livekit.io/telephony/llms.txt](https://docs.livekit.io/telephony/llms.txt).

Every page of the site in a single file is available at [https://docs.livekit.io/llms-full.txt](https://docs.livekit.io/llms-full.txt), but this file is very large and is not suitable for all use cases. For more information about LLMs.txt, see [llmstxt.org](https://llmstxt.org/).

## Agent debugger

The LiveKit CLI includes `lk agent debugger`, a harness that lets a coding agent live-test the agent it's building. The debugger runs your agent locally in the background, and the coding agent plays the user one turn at a time. Each turn prints the agent's reply along with the tool calls, handoffs, and errors that produced it, so the coding agent can see why the agent did what it did, not only what it said.

By default, the debugger doesn't use audio or a LiveKit room, so a turn costs only your agent's own LLM and tool calls. That makes it cost-effective enough to run after every change. To test transcription and endpointing, or an agent that uses a realtime model, start it with the `--audio` flag to speak each turn into your agent's full audio pipeline. To learn more, see [Audio mode](https://docs.livekit.io/testing/debugger.md#audio-mode).

```shell
lk agent debugger start
lk agent debugger say "Hi, what can you do?"
lk agent debugger say "Book me a table for two tonight"
lk agent debugger restart   # after editing the agent's code
lk agent debugger stop

```

The `debugging-livekit-agents` skill teaches your coding agent to use the debugger, and it's included when you [install the skills](#agent-skills). Or add the following to your `AGENTS.md` so your coding agent tries its changes:

```markdown
After changing the agent, try it with `lk agent debugger` before calling the change done. Start the agent with `lk agent debugger start`, send user turns with `lk agent debugger say "..."`, and read the tool calls in each turn as well as the reply. Run `lk agent debugger restart` after every code edit, since a running session keeps the old code. Use `say --logs` to see a tool's traceback next to the turn that raised it, and `lk agent debugger stop` when done.

```

- **[CLI Agent Debugger guide](https://docs.livekit.io/testing/debugger.md)**: Try your agent from a script or coding agent, one turn at a time.

- **[Agent debugger reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/testing.md#debugger)**: Every `lk agent debugger` subcommand, option, and the JSON output format.

## Session data

The `lk analytics session` commands give a coding agent the [Agent insights](https://docs.livekit.io/testing/observability/insights.md) data of your deployed agent: the transcripts, logs, traces, metrics, and recordings of its sessions. With this data, your coding agent finds the problems that users have with your agent, such as slow turns, tool errors, and interruptions. It then changes your code, tries the change with the [agent debugger](#agent-debugger) or a [simulation](https://docs.livekit.io/testing/simulations.md), and deploys it.

These commands need [user auth](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth) and the Admin role on the project. Sign in once, then ask your coding agent to read your sessions:

```shell
lk cloud auth
lk analytics session list --json
lk analytics session transcript SESSION_ID --json
lk analytics session logs SESSION_ID --json

```

Session data exists only for sessions that ran with agent observability on, and LiveKit deletes it 30 days after a session ends by default. To learn more, see [Agent insights](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md#observability).

To get started, paste this prompt into your coding agent:

```text
Read my deployed agent's sessions from the last day with `lk analytics session list --since 24h --json`. For sessions with errors or slow turns, read their transcripts, logs, and traces. Find the most common problem, fix it, and try the fix with the agent debugger.

```

> 🔥 **Session data contains personal information**
> 
> Transcripts, recordings, and logs can contain personal information about the people who talk to your agent. To remove it before LiveKit stores it, turn on [PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md) for your project.

- **[Sessions reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md)**: Every `lk analytics session` command and option.

- **[Agent insights](https://docs.livekit.io/testing/observability/insights.md)**: What LiveKit Cloud records for each session, and how long it keeps it.

## Best practices

To construct your own `AGENTS.md` file or agent skills, consider the following best practices to help your coding agent get the most out of LiveKit's tools:

- Begin with a starter project. The [Python](https://github.com/livekit-examples/agent-starter-python) and [Node.js](https://github.com/livekit-examples/agent-starter-node) starters include working agents, tests, and an optimized `AGENTS.md`. Create yours with `lk agent init my-agent --template agent-starter-python`, or `--template agent-starter-node` for Node.js, so it also gets the Agent Skills.
- Read the docs like a human: browse the table of contents first (`lk docs overview`), search docs second (`lk docs search`), and search code third (`lk docs code-search`). Browsing gives full context, while search only gives fragments.
- Always check the docs before writing LiveKit code. The APIs change frequently and training data goes stale.
- Start from real sessions. Before you change a deployed agent, read the [session data](#session-data) of the calls that went wrong, and confirm the cause in the logs and traces.
- Try every change before calling it done. Drive a few turns with the [agent debugger](#agent-debugger) and read the tool calls, not only the reply. Restart the debugger after each edit.
- Use code search to answer detailed questions about a class or method that isn't present in the docs.
- If the docs don't match the package installed or something breaks after an upgrade, check the changelog (`lk docs changelog`).
- Search results only show excerpts, so always fetch the full page with `lk docs get-page` to see prerequisites and related options.
- Practice TDD with the [agent testing tools](https://docs.livekit.io/testing/overview.md) in the Python and Node.js Agents SDKs. The testing guide also has advice on CI setup.
