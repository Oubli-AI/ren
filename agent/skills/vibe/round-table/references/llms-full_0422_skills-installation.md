
## Skills installation

## Overview

The `lk skills` command installs LiveKit's [Agent Skills](https://docs.livekit.io/intro/coding-agents.md#agent-skills) from the [livekit/agent-skills](https://github.com/livekit/agent-skills) repository into the coding agents on your machine, and adds the [LiveKit Docs MCP server](https://docs.livekit.io/reference/developer-tools/docs-mcp.md) to each agent's MCP configuration. Requires LiveKit CLI `v2.19.0` or later. To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

```shell
# Install every skill and the Docs MCP server for the agents detected on this machine
lk skills install

# See what's installed and whether it's current
lk skills list

# Pull the latest skills
lk skills update

# Uninstall
lk skills remove

```

### Supported coding agents

Pass these IDs to `--agent` to target specific coding agents. Without `--agent`, `lk skills install` prompts with the detected agents preselected, or uses them directly with `--yes`. To add the Docs MCP server where the CLI can't, see [Docs MCP server](https://docs.livekit.io/reference/developer-tools/docs-mcp.md#manual-install).

| Agent | ID | Docs MCP server |
| --- | --- | --- |
| Claude Code | `claude-code` | Yes |
| Codex | `codex` | Yes |
| Cursor | `cursor` | Yes |
| GitHub Copilot | `github-copilot` | Yes |
| Gemini CLI | `gemini-cli` | Yes |
| OpenCode | `opencode` | Yes |
| Windsurf | `windsurf` | With `--global` |
| Amp | `amp` | No |
| Cline | `cline` | No |
| Goose | `goose` | No |

### Project and global installs

By default, `lk skills` works on the current project's agent directories. Pass `--global` (`-g`) to use your user-level agent directories, so the skills apply to every project on your machine.

### Lock file

Installs are recorded in `skills-lock.json` in the project, or `~/.agents/.skill-lock.json` with `--global`. Commit `skills-lock.json` along with the skills. [`npx skills`](https://skills.sh/) and `gh skill` use the same lock files, so they can update skills that `lk skills` installed.

### Local edits

The CLI never overwrites or removes a skill you've edited locally unless you pass `--force`. LiveKit skills it didn't install, such as copies committed to a starter template, are replaced by `install` and `update` once you confirm, and kept by `remove` unless you pass `--force`. Pass `--yes` to accept prompts in scripts and CI.

## Commands

### install

Install every LiveKit skill, or only the ones you name, and add the Docs MCP server to each agent's MCP configuration.

```shell
lk skills install [options] [SKILL ...]
# or
lk skills add [options] [SKILL ...]

```

Options for `install`/`add`:

- `--agent AGENT` (alias `-a`): Coding AGENT to target; repeat for several (claude-code, codex, cursor, github-copilot, gemini-cli, opencode, windsurf, amp, cline, goose).
- `--global` (alias `-g`): Use your user-level agent directories instead of the current project.
- `--skip-mcp`: Don't add the Docs MCP server to agent configs.
- `--force`: Overwrite skills you've edited locally.
- `--json` (alias `-j`): Output as JSON.

#### Examples

Install for Claude Code and Codex only:

```shell
lk skills install --agent claude-code --agent codex

```

Install a single skill without touching MCP configuration:

```shell
lk skills install building-livekit-agents --skip-mcp

```

### list

Show the available skills, where each one is installed and whether it's current, and each agent's Docs MCP server setup.

```shell
lk skills list [options]
# or
lk skills ls [options]

```

Options for `list`/`ls`:

- `--global` (alias `-g`): Use your user-level agent directories instead of the current project.
- `--json` (alias `-j`): Output as JSON.

### update

Update every installed LiveKit skill, or only the ones you name, to the published set, adding new skills and removing retired ones.

```shell
lk skills update [options] [SKILL ...]
# or
lk skills upgrade [options] [SKILL ...]

```

Options for `update`/`upgrade`:

- `--global` (alias `-g`): Use your user-level agent directories instead of the current project.
- `--force`: Overwrite skills you've edited locally.
- `--json` (alias `-j`): Output as JSON.

### remove

Remove every LiveKit skill, or only the ones you name, from agent skills directories. The CLI asks before deleting. MCP configuration is left as is.

```shell
lk skills remove [options] [SKILL ...]
# or
lk skills rm [options] [SKILL ...]
# or
lk skills uninstall [options] [SKILL ...]

```

Options for `remove`/`rm`/`uninstall`:

- `--agent AGENT` (alias `-a`): Coding AGENT to target; repeat for several (claude-code, codex, cursor, github-copilot, gemini-cli, opencode, windsurf, amp, cline, goose).
- `--global` (alias `-g`): Use your user-level agent directories instead of the current project.
- `--force`: Also remove skills you've edited, and LiveKit skills lk didn't install.
- `--json` (alias `-j`): Output as JSON.

## New projects

[`lk agent init`](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent.md#init) asks which coding agents to install skills for. Pass `--skills` to install for the detected agents without asking, or `--skills=false` to skip. To add skills later, run `lk skills install` in the project.

The starter projects don't bundle the skills, so run `lk skills install` in any project created another way.
