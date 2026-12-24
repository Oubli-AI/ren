
## Docs MCP server

## Overview

The LiveKit Docs MCP server gives coding agents direct access to LiveKit documentation, code search, changelogs, and examples through the [Model Context Protocol](https://modelcontextprotocol.io/). Install it in your IDE or coding agent to get accurate, up-to-date LiveKit answers without leaving your editor.

For a broader guide on setting up coding agents with LiveKit expertise, including the CLI and agent skills, see [Coding agent support](https://docs.livekit.io/intro/coding-agents.md). The [Agent Skills](https://docs.livekit.io/reference/developer-tools/agent-skills.md) reference covers LiveKit's skills. Installing them with the LiveKit CLI or the Claude Code plugin also sets up this server.

## Server URL

```text
https://docs.livekit.io/mcp

```

The server uses the Streamable HTTP transport. If your client asks for a transport type, select `http` or "Streamable HTTP".

## Installation

### LiveKit CLI

The [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli) adds the server to Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, OpenCode, and Windsurf (with `--global`), along with LiveKit's [Agent Skills](https://docs.livekit.io/reference/developer-tools/agent-skills.md):

```shell
lk skills install

```

Run it in your project directory, or add `--global` to install for all projects. For options, see [Skills installation](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills.md#install).

### Manual installation

To add the server to a client yourself:

**Cursor**:

Click this button to install the MCP server in [Cursor](https://www.cursor.com/):

![Install MCP Server in Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)

Or add it manually to your MCP configuration:

```json
{
  "livekit-docs": {
    "url": "https://docs.livekit.io/mcp"
  }
}

```

---

**Claude Code**:

Run the following command in your terminal:

```shell
claude mcp add --transport http livekit-docs https://docs.livekit.io/mcp

```

---

**VS Code**:

Add the MCP server to your workspace by creating or editing `.vscode/mcp.json`:

```json
{
  "servers": {
    "livekit-docs": {
      "type": "http",
      "url": "https://docs.livekit.io/mcp"
    }
  }
}

```

Or install it using the VS Code CLI:

```shell
code --add-mcp '{"name":"livekit-docs","type":"http","url":"https://docs.livekit.io/mcp"}'

```

---

**Codex**:

Run the following command in your terminal:

```shell
codex mcp add --url https://docs.livekit.io/mcp livekit-docs

```

#### Other clients

The following clients also support the LiveKit Docs MCP server:

**Gemini CLI:**

```shell
gemini mcp add --transport http livekit-docs https://docs.livekit.io/mcp

```

**Google Antigravity** - Add to `~/.gemini/antigravity/mcp_config.json`:

```json
{
  "mcpServers": {
    "livekit-docs": {
      "serverUrl": "https://docs.livekit.io/mcp"
    }
  }
}

```

**Copilot CLI** - Create or edit `~/.copilot/mcp-config.json`:

```json
{
  "mcpServers": {
    "livekit-docs": {
      "type": "http",
      "url": "https://docs.livekit.io/mcp",
      "tools": ["*"]
    }
  }
}

```

For any other MCP-compatible client, add the server URL `https://docs.livekit.io/mcp` with HTTP transport.

## Available tools

The MCP server exposes the following tools:

| Tool | Description |
| --- | --- |
| `get_docs_overview` | Get an overview of the documentation site and its sections. Pass a `section` path, such as `/agents`, to get the full table of contents for that section with a description for every page. |
| `get_pages` | Render one or more documentation pages as markdown by relative path. Also supports fetching code from public LiveKit GitHub repositories by URL. |
| `docs_search` | Search the documentation by keyword. Returns page titles, hierarchical placement, and content snippets. Supports parallel queries. |
| `get_changelog` | Get recent releases and changelog entries for any LiveKit SDK or package. Accepts repository IDs or package identifiers. |
| `submit_docs_feedback` | Submit constructive feedback on the LiveKit documentation site or a specific page. |
| `code_search` | Search code across public LiveKit GitHub repositories. Use code identifiers like class names and function names, not natural language. |
| `get_pricing_info` | Get LiveKit Cloud pricing information including plans, feature comparison matrix, inference model pricing, and calculator assumptions. |

The same capabilities are available through the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli/docs.md) via the `lk docs` subcommand.

## Resources

The server also exposes the following MCP resources:

| Resource | URI | Description |
| --- | --- | --- |
| LiveKit SDKs | `livekit://sdks` | List of all LiveKit SDK repositories with package names for cross-referencing dependencies. |
| Docs overview | `livekit://docs/overview` | Complete documentation overview including table of contents and page descriptions. |

---

### Agents framework

---

## Python

_Content not available for /reference/python/livekit/agents/_
