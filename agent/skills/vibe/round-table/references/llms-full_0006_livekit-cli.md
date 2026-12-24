
## LiveKit CLI

## Overview

The LiveKit CLI (`lk`) is the essential developer tool for building agents with LiveKit. Use it to set up your coding agent, scaffold an agent, run and test it locally, deploy it to LiveKit Cloud, and read its sessions to find and fix problems. It also manages your LiveKit Cloud account, rooms, and telephony.

- **[GitHub repository](https://github.com/livekit/livekit-cli)**: Source code and releases for the LiveKit CLI.

## Get started

To install the CLI and link a project, see the [CLI setup guide](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#setup).

## Agent workflow

A typical agent goes from template to deployment in a few commands. Then you read its sessions to find and fix problems:

```shell
lk cloud auth              # Sign in to LiveKit Cloud as yourself
lk agent init my-agent     # Scaffold an agent and set up your coding agent
cd my-agent
lk agent console           # Talk to it locally
lk agent simulate text     # Test it against simulated users
lk agent create            # Deploy it to LiveKit Cloud
lk agent deploy            # Deploy each new version
lk analytics session list  # Read its sessions to find and fix problems

```

These commands use [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), the default in LiveKit CLI `v3.0.0` and later. To use an API key instead, see [API key authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#api-key-auth).

`lk a` is short for `lk agent`.

### Set up your coding agent

`lk agent init` offers to add LiveKit's [Agent Skills](https://docs.livekit.io/intro/coding-agents.md#agent-skills) and the [Docs MCP server](https://docs.livekit.io/reference/developer-tools/docs-mcp.md) to Claude Code, Codex, Cursor, and other coding agents in your new project. For an existing project, run `lk skills install` in its directory, or add `--global` to install for all projects. `lk docs` searches and fetches the LiveKit docs from the terminal.

- **[Skills installation reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills.md)**: Install, update, and remove skills with `lk skills`.

- **[Docs search reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/docs.md)**: Search and read the docs with `lk docs`.

### Build and run locally

`lk agent init` scaffolds a Python or Node.js agent from a starter template. `lk agent console` lets you talk to it through your microphone, `lk agent dev` runs it with auto-reload, and `lk agent start` runs it in production mode.

- **[Agent development reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent.md)**: Reference for `init`, `dev`, `start`, and `console`.

### Test it

`lk agent debugger` lets a [coding agent](https://docs.livekit.io/intro/coding-agents.md) or script talk to your agent one turn at a time and see the tool calls and errors behind each reply. `lk agent simulate` runs whole conversations against simulated users and scores them.

- **[Agent testing reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/testing.md)**: Reference for `debugger` and `simulate`.

### Deploy to LiveKit Cloud

`lk agent create` registers your agent with LiveKit Cloud and deploys its first version. After that, `lk agent deploy` builds and deploys each new version. Other commands check status, stream logs, manage secrets, and roll back.

- **[Agent deployment reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md)**: Reference for deploying and managing agents on LiveKit Cloud.

### Improve your agent

After your agent takes real calls, `lk analytics session` reads the observability data of its sessions: transcripts, logs, traces, metrics, and recordings. A [coding agent](https://docs.livekit.io/intro/coding-agents.md) can read this data to find the problems that users have with your agent, change your code to fix them, test the change with `lk agent simulate`, and deploy it. These commands need [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth). They read data only from sessions that run while [agent observability](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md#observability) is on for the project.

```shell
lk cloud auth
lk analytics session list --json
lk analytics session transcript SESSION_ID --json

```

For example, give your coding agent this prompt:

```text
Use lk analytics to read yesterday's sessions in project my-project, find the most common problems, and fix them.

```

Name the project in the prompt. Otherwise, the coding agent uses your default project.

- **[Session analytics reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md)**: Reference for finding sessions and reading their observability data.

## Manage LiveKit Cloud

Sign in with your LiveKit Cloud account to manage projects, members, API keys, and webhooks:

```shell
lk cloud auth
lk project create my-project --user-data-recording
lk project invite create teammate@example.com --role admin --project my-project

```

Most commands take the `--json` option, so scripts and [coding agents](https://docs.livekit.io/intro/coding-agents.md) can read the output.

To learn more, see the following topics:

- [Authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md): Sign in to LiveKit Cloud with your user account or an API key.
- [Projects](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md): Switch projects, and create and configure LiveKit Cloud projects.

## Other commands

The CLI also covers the rest of LiveKit:

- [App templates](https://docs.livekit.io/reference/developer-tools/livekit-cli/app.md): Create agents, frontends, and mobile apps from templates.
- [Rooms and participants](https://docs.livekit.io/reference/developer-tools/livekit-cli/rooms.md): Manage rooms, create tokens, and dispatch agents.
- [Egress and ingress](https://docs.livekit.io/reference/developer-tools/livekit-cli/egress-ingress.md): Record, stream, and import media.
- [Telephony](https://docs.livekit.io/reference/developer-tools/livekit-cli/telephony.md): Manage SIP trunks, dispatch rules, and phone numbers.
- [Load testing](https://docs.livekit.io/reference/developer-tools/livekit-cli/perf.md): Load test rooms and agents.
