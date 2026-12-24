LiveKit docs › Reference › Developer tools › LiveKit CLI › Overview

---

# LiveKit CLI

> Install the LiveKit CLI, sign in to LiveKit Cloud, set up your coding agent, and find the reference for every command.

## Overview

The LiveKit CLI (`lk`) is the essential developer tool for LiveKit agents. Use it to build, test, and deploy an agent, and then to read the data from its sessions to find and fix problems. It also manages your LiveKit Cloud projects, members, API keys, and webhooks. For an introduction to its workflows, see [LiveKit CLI](https://docs.livekit.io/intro/basics/cli.md).

- **[GitHub repository](https://github.com/livekit/livekit-cli)**: Source code and releases for the LiveKit CLI.

## Command reference

Each reference page covers one group of commands:

| Page | Commands |
| --- | --- |
| [Authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md) | `lk cloud` |
| [Projects](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md) | `lk project` |
| [Skills installation](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills.md) | `lk skills` |
| [Agent development](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent.md) | `lk agent init`, `dev`, `start`, `console` |
| [Agent testing](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/testing.md) | `lk agent debugger`, `simulate` |
| [Deploy agents](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md) | `lk agent create`, `deploy`, `promote`, `rollback`, `versions`, `delete`, `config`, `dockerfile` |
| [Manage deployed agents](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment/manage.md) | `lk agent status`, `list`, `logs`, `restart`, `update`, `secrets`, `update-secrets` |
| [Private links](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment/private-links.md) | `lk agent private-link` |
| [Session analytics](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md) | `lk analytics` |
| [App templates](https://docs.livekit.io/reference/developer-tools/livekit-cli/app.md) | `lk app` |
| [Rooms and participants](https://docs.livekit.io/reference/developer-tools/livekit-cli/rooms.md) | `lk room`, `lk token`, `lk dispatch` |
| [Egress and ingress](https://docs.livekit.io/reference/developer-tools/livekit-cli/egress-ingress.md) | `lk egress`, `lk ingress` |
| [Telephony](https://docs.livekit.io/reference/developer-tools/livekit-cli/telephony.md) | `lk sip`, `lk number` |
| [Load testing](https://docs.livekit.io/reference/developer-tools/livekit-cli/perf.md) | `lk perf` |
| [Docs search](https://docs.livekit.io/reference/developer-tools/livekit-cli/docs.md) | `lk docs` |

Run `lk <command> --help` for any command's options.

## Setup

### Install the CLI

**macOS**:

Install the LiveKit CLI with [Homebrew](https://brew.sh/):

```text
brew install livekit-cli

```

---

**Linux**:

```text
curl -sSL https://get.livekit.io/cli | bash

```

> 💡 **Tip**
> 
> You can also download the latest precompiled binaries [here](https://github.com/livekit/livekit-cli/releases/latest).

---

**Windows**:

```text
winget install LiveKit.LiveKitCLI

```

> 💡 **Tip**
> 
> You can also download the latest precompiled binaries [here](https://github.com/livekit/livekit-cli/releases/latest).

---

**From Source**:

This repo uses [Git LFS](https://git-lfs.github.com/) for embedded video resources. Please ensure git-lfs is installed on your machine before proceeding.

```text
git clone github.com/livekit/livekit-cli
make install

```

### Update the CLI

Update the CLI regularly to get new features and fixes. To update it, run:

```shell
lk update

```

The command runs the upgrade command of Homebrew, `winget`, or the Linux install script, whichever one installed the CLI. To check for a newer version without an update, run `lk can-update`. In LiveKit CLI `v3.0.0` or later, both commands show a warning before an update to a new major version, with a link to the migration guide for that version.

If your CLI has no `lk update` command, or the command can't tell how you installed the CLI, use the command for your system:

**macOS**:

Update the LiveKit CLI with [Homebrew](https://brew.sh/):

```text
brew update && brew upgrade livekit-cli

```

---

**Linux**:

```text
curl -sSL https://get.livekit.io/cli | bash

```

> 💡 **Tip**
> 
> You can also download the latest precompiled binaries [here](https://github.com/livekit/livekit-cli/releases/latest).

---

**Windows**:

```text
winget upgrade LiveKit.LiveKitCLI

```

> 💡 **Tip**
> 
> You can also download the latest precompiled binaries [here](https://github.com/livekit/livekit-cli/releases/latest).

---

**From Source**:

This repo uses [Git LFS](https://git-lfs.github.com/) for embedded video resources. Please ensure git-lfs is installed on your machine before proceeding.

Before updating, make sure you've recently pulled the latest changes from `main`.

```text
make install

```

### Add a project

Sign in to LiveKit Cloud with your account, then follow the instructions in your browser:

```shell
lk cloud auth

```

To learn more, see [User authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth).

To use an API key instead, for example in CI or with a self-hosted server, see [API key authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#api-key-auth).

### Create an agent

Scaffold an agent, talk to it locally, and deploy it to LiveKit Cloud:

```shell
lk agent init my-agent --template agent-starter-python
cd my-agent
lk agent console
lk agent create

```

`lk agent init` also offers to set up your coding agent in the new project. `lk agent create` registers the agent and deploys its first version. After that, run `lk agent deploy` to ship each new version.

### Set up your coding agent

Install LiveKit's [Agent Skills](https://docs.livekit.io/intro/coding-agents.md#agent-skills) and the Docs MCP server into your coding agents. Run it in your project directory, or add `--global` to install for all projects. For options, see [Skills installation](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills.md).

```shell
lk skills install

```

## App templates

The CLI creates projects from first-party templates, with your project credentials already configured. To create an agent, use `lk agent init`:

```shell
lk agent init my-agent --template agent-starter-python
# or: --template agent-starter-node

```

Without `--template`, `lk agent init` asks for Python or Node.js. For frontends, mobile apps, and other apps, use [`lk app create`](https://docs.livekit.io/reference/developer-tools/livekit-cli/app.md#create). For the list of templates and how the two commands differ, see [App templates](https://docs.livekit.io/reference/developer-tools/livekit-cli/app.md).

## Docs search

Search the docs, fetch pages, and search SDK source code from your terminal, which also gives [coding agents](https://docs.livekit.io/intro/coding-agents.md) up-to-date LiveKit references:

```shell
lk docs search "voice agent quickstart"

```

- **[Docs search reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/docs.md)**: Full command reference for `lk docs`.

---

This document was rendered at 2026-12-24T14:31:44.083Z.
For the latest version of this document, see [https://docs.livekit.io/reference/developer-tools/livekit-cli.md](https://docs.livekit.io/reference/developer-tools/livekit-cli.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).