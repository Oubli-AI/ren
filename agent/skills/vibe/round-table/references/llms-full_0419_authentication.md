
## Authentication

## Overview

The LiveKit CLI signs in to LiveKit Cloud with user authentication or API key authentication. User authentication uses your LiveKit Cloud account, and commands run with your [role](https://docs.livekit.io/reference/api.md#roles) in each project. Use it for your own work in a terminal, and for work by your coding agents. API key authentication uses the API key and secret of one project, and commands run in that project only. Use it for automation that runs without you, such as CI, and for self-hosted servers. To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

|  | User authentication | API key authentication |
| --- | --- | --- |
| Use it for | Your work in a terminal, and work by your coding agents | CI, servers, and other automation that runs alone, and self-hosted servers |
| Commands run in | Each project that you can access, with your role | One project |
| Credentials | A session that you renew in a browser | An API key and secret for the project |
| Commands | Most commands, including the commands for sessions, LiveKit Cloud projects, members, API keys, and webhooks | Most commands, but not the commands for sessions, LiveKit Cloud projects, members, API keys, or webhooks |

## User authentication

User authentication uses your LiveKit Cloud account. Use it to read the observability data of your agent's sessions, such as transcripts, logs, traces, and metrics, and to manage LiveKit Cloud projects, members, API keys, and webhooks. These commands work only with user authentication.

User authentication is the default in LiveKit CLI `v3.0.0` and later. To update the CLI, see [Updates](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#updates).

### Sign in and renew

The `lk cloud auth` command asks for a device name and opens a browser page for you to confirm. It stores the session in `~/.livekit/cli-config.yaml`, with a list of your projects so that you can refer to them by name. Without an interactive terminal, such as when a coding agent runs it, the command prints the sign-in link, names the device after the host, and waits for you to open the link.

```shell
lk cloud auth

```

A session lasts 30 days and doesn't refresh. To renew it, sign in again.

### Sign out

The `lk cloud auth --revoke` command ends your session and removes it from your CLI configuration. The short-lived tokens that the CLI already got for the session stay valid until they expire. Signing out doesn't revoke the service account keys that the CLI created for your agents and apps.

```shell
lk cloud auth --revoke

```

### Run commands

After you sign in, every command uses user authentication.

```shell
lk project list

```

To run a command with an API key instead, pass `--legacy-auth`. A command that works with both authentication methods can give a different result. For example, `lk project list` shows every LiveKit Cloud project that you can access, and `lk project list --legacy-auth` shows only the projects in your CLI configuration.

With user authentication, the room, token, dispatch, telephony, egress, ingress, and agent deployment commands don't need an API key on your machine. For each request, the CLI gets a short-lived token for the project from the [LiveKit Cloud API](https://docs.livekit.io/reference/api.md). A command takes its project from the `--project` option, or from your [default project](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#set-default) if you don't name one. Both authentication methods share one default project.

To call the LiveKit Cloud API from your own code with the same session, see [Use a token in a script](https://docs.livekit.io/reference/api.md#scripts).

### API keys for agents and apps

Your user authentication session signs in the CLI, but an agent or app connects to LiveKit Cloud on its own.

`lk agent dev` runs the agent on a short-lived token from your session instead of an API key, even if you have a key. The CLI renews the token while the agent runs, and doesn't create a key. The agent needs `livekit-agents` `v1.9.1` or later for Python, or `@livekit/agents` `v1.11.1` or later for Node.js. With an older SDK, the CLI uses an API key that you already have for the project, from the `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` environment variables, the agent's `.env.local` or `.env` file, or your CLI configuration. If it finds no key, it asks you to update the SDK. To run the agent on an API key instead, pass `--legacy-auth`, or pass `--api-key` and `--api-secret`.

The other commands that give an agent or app a key, such as `lk agent start` and `lk app create`, use the first of these that they find:

- A key for the project in the `.env.local` or `.env` file of the agent or app.
- A key that the CLI saved for the project in your CLI configuration.
- A new [service account key](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#key-create), which the CLI creates and saves in your CLI configuration. A service account key keeps working after you lose access to the project. To create a key, you need the Admin role.
- A key that you enter in a terminal. Without a terminal, most commands fail and say how to provide a key.

The CLI doesn't write a key into the agent's directory when it runs the agent. Only `lk agent init`, `lk app create`, and `lk app env --write` write a `.env` file.

To run an agent with a different key, pass `--api-key` and `--api-secret`. `lk agent console` and `lk agent debugger` start the agent without a key if they don't find one, but an agent that uses [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) needs a key.

## API key authentication

API key authentication uses the API key and secret of one project. Use it for CI, servers, and other automation that runs without you, and for a self-hosted LiveKit server.

To link a LiveKit Cloud project, run `lk cloud auth --legacy-auth`. The command opens a browser page to sign in to LiveKit Cloud and select one project. LiveKit Cloud creates an API key for your CLI, and the CLI adds the project to your configuration. To link more projects, run the command again.

```shell
lk cloud auth --legacy-auth

```

User authentication is the default whether or not you're signed in. To use an API key, pass `--legacy-auth` to each command, or set `LIVEKIT_LEGACY_AUTH=1` to use API keys for every command, for example in CI. For a self-hosted server, also pass `--legacy-auth` or set `LIVEKIT_LEGACY_AUTH=1`. The CLI doesn't detect a self-hosted server. The `--dev` option, for a [local server in dev mode](https://docs.livekit.io/transport/self-hosting/local.md#dev-mode), also uses API key authentication.

If your CLI configuration has API keys and no user is signed in, the first command that needs authentication asks whether to sign in or to keep using API keys. It asks only in a terminal, and not in CI or with `--yes`. If you keep using API keys, the CLI saves `auth_mode: legacy` in your CLI configuration, and every command uses API key authentication. To use user authentication again, run `lk cloud auth`.

To add a self-hosted server, or a project with an API key that you already have, use [`lk project add`](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#add). You can also pass the credentials with the global `--url`, `--api-key`, and `--api-secret` options, or with the `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` environment variables. Passing `--api-key` or `--api-secret` on the command line uses API key authentication. The environment variables don't. User authentication ignores them, except when a command gives an agent an API key. To learn more, see [API keys for agents and apps](#app-keys).

### Revoke

Revoking an authorization revokes the API keys that `lk cloud auth --legacy-auth` created for a project, and removes the project from your CLI configuration. To revoke a project other than the default, pass its name with `--project`:

```shell
lk cloud auth --revoke --legacy-auth --project my-project

```

This also revokes the keys that `lk agent init`, `lk app create`, and `lk app env` copied into `.env` files with API key authentication. Agents and apps that use those keys stop working. It doesn't revoke the service account keys that these commands create with user authentication.

## Command reference

These are the options for the `lk cloud` commands.

### Sign in

```shell
lk cloud auth [options]

```

Options for `auth`:

- `--revoke` (alias `-R`): Sign out: revoke the session of the user selected with `--user`, or the default user, and remove them from the CLI. Access tokens that lk already fetched for that session stay valid until they expire. With `--legacy-auth`, revoke an API key that lk cloud auth `--legacy-auth` claimed instead, for the project selected with `--project` or the default project, and remove that project from the CLI.
- `--project PROJECT`: After signing in, make PROJECT (its name or ID) the default project that later commands act on. It doesn't affect the sign-in itself. With `--legacy-auth` `--revoke`, the project whose API key to revoke.
- `--timeout SECONDS` (alias `-t`): Number of SECONDS to attempt authentication before giving up. Default: `900`.
- `--poll-interval SECONDS` (alias `-i`): Number of SECONDS between poll requests while waiting. Default: `4`.

### Show the current user

Show the user that you're signed in as with user authentication.

```shell
lk cloud whoami

```

Options for `whoami`:

- `--json` (alias `-j`): Output as JSON.
