
## Migrate to LiveKit CLI 3.0

## Overview

LiveKit CLI 3.0 uses your LiveKit Cloud sign-in instead of a project's API key. Sign in once with `lk cloud auth`, and each command runs with your [role](https://docs.livekit.io/reference/api.md#roles) in the project. To keep using an API key, pass `--legacy-auth` or set `LIVEKIT_LEGACY_AUTH=1`.

Find your setup in the table:

| Your setup | What happens in 3.0 | What to do |
| --- | --- | --- |
| You signed in with `--user-auth` on 2.x. | Nothing changes. The `--user-auth` option still works, but you don't need it anymore. | Nothing. |
| You run CI or a script with a LiveKit Cloud API key, and nobody is signed in. | Commands fail, and the error says how to sign in or use an API key. | Set `LIVEKIT_LEGACY_AUTH=1`. For details, see [Prepare CI](#ci). |
| You linked projects with `lk cloud auth` on 2.x, and nobody is signed in. | In a terminal, the first command asks whether to sign in or keep using API keys. | Choose one. For details, see [Keep using API keys](#keep-api-keys). |
| You're signed in, and your shell or a script sets `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`. | Commands run as you, and ignore the key in those variables. Commands that run an agent, such as `lk agent start`, still pass the key to the agent. `lk agent dev` runs the agent on a token from your sign-in instead. | To use the key, set `LIVEKIT_LEGACY_AUTH=1` or pass `--legacy-auth`. |
| You use a self-hosted LiveKit server. | The CLI doesn't detect a self-hosted server, so commands try to sign in to LiveKit Cloud. | Set `LIVEKIT_LEGACY_AUTH=1` or pass `--legacy-auth`. |
| You pass `--dev` for a local LiveKit server. | Nothing changes. The `--dev` option uses the API key of the local server. | Nothing. |

## Prepare CI

To keep using API keys in CI, set `LIVEKIT_LEGACY_AUTH=1` in the environment of the job. Without it, CI commands fail in 3.0. The variable works from `v2.20.2`, so you can set it before you update. A job that installs the latest CLI gets 3.0.

For example, in a GitHub Actions workflow:

```yaml
env:
  LIVEKIT_LEGACY_AUTH: '1'
  LIVEKIT_URL: ${{ secrets.LIVEKIT_URL }}
  LIVEKIT_API_KEY: ${{ secrets.LIVEKIT_API_KEY }}
  LIVEKIT_API_SECRET: ${{ secrets.LIVEKIT_API_SECRET }}

```

To use an API key for a single command, pass `--legacy-auth`:

```shell
lk room list --legacy-auth

```

## Update the CLI

Run `lk update`. It detects how you installed the CLI (Homebrew, `winget`, or the Linux install script) and runs the upgrade command for that installer.

```shell
lk update

```

The `lk update` command is available from `v2.19.1`. To update an earlier version, see the [LiveKit CLI overview](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#updates).

## Keep using API keys on your machine

If you saved API keys before 3.0 with `lk cloud auth` or `lk project add`, the CLI asks how to authenticate. It asks on the first command that runs in a terminal while nobody is signed in:

- **Sign in now:** the command runs as you, and so do later commands.
- **Keep using API keys:** the CLI saves the choice in `~/.livekit/cli-config.yaml` and doesn't ask again.

The CLI doesn't ask when stdin isn't a terminal, when you pass `--yes`, or when the `CI` environment variable is set. The command fails instead. To use API keys in these cases, set `LIVEKIT_LEGACY_AUTH=1` or pass `--legacy-auth`.

To switch to your account later, run `lk cloud auth`. Signing in replaces the choice to keep using API keys.

Your account and your API keys share one default project. If you sign in and set a default project that has no API key in your CLI configuration, commands that use an API key have no default project. If you use both authentication methods, pass `--project` with the project's name to commands that use an API key.

## How the CLI chooses an authentication method

For each command, the CLI uses your account or an API key. It uses the first rule in the following list that matches:

1. If you pass `--legacy-auth`, the CLI uses an API key.
2. If you pass `--user-auth`, the CLI uses your account.
3. If `LIVEKIT_LEGACY_AUTH` is `1` or `true`, the CLI uses an API key.
4. If you pass `--dev`, the CLI uses the API key of the local server.
5. If you pass `--api-key` or `--api-secret` on the command line, the CLI uses an API key.
6. If you chose to keep using API keys on this machine, the CLI uses an API key.
7. Otherwise, the CLI uses your account.

The CLI doesn't consider whether you're signed in, which keys you saved, or the `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` variables. If a command runs as your account and you're not signed in, the CLI asks you to sign in. In the cases that [Keep using API keys](#keep-api-keys) lists, it doesn't ask, and the command fails.

## Changes that can break scripts

These changes can break a script or CI job that worked with 2.x.

### Authentication

API keys are no longer the default:

- Scripts, CI, and self-hosted setups that use an API key fail unless they pass `--legacy-auth` or set `LIVEKIT_LEGACY_AUTH=1`.
- When you're signed in, `lk agent dev` runs the agent on a token from your sign-in, and ignores your API keys. The agent needs `livekit-agents` `v1.9.1` or later for Python, or `@livekit/agents` `v1.11.1` or later for Node.js. With an older SDK, the CLI falls back to an API key that you already have for the project, or fails and asks you to update the SDK. To run the agent on an API key, pass `--legacy-auth`. To learn more, see [API keys for agents and apps](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#app-keys).
- The `lk analytics session list` and `lk analytics session get` commands require you to sign in. They no longer read sessions with an API key, including with `lk analytics --experimental`. The `--experimental` option is still accepted and does nothing. To page through sessions, pass `--cursor` instead of `--page`.

### Confirmations

Commands that can't be undone or that cost money ask you to confirm. When the CLI can't ask, these commands need `--yes`. The CLI can't ask when the `CI` environment variable is set, or when stdin or stdout isn't a terminal. These commands are:

- The delete commands for workspaces, projects, API keys, webhooks, agents, and Agent Builder agents, including `lk workspace delete` and `lk workspace project delete`.
- The `lk project member remove` and `lk workspace member delete` commands.
- The `lk agent update-secrets --overwrite` command.
- The `lk number purchase` and `lk number release` commands.

### Output

Some commands print different output:

- The CLI prints JSON only when you pass `--json`:
  - The `lk room create` and `lk room update` commands print the room as a table, like `lk room list`.
  - The `lk room participants get` command prints the details of the participant as text.
  - The `lk room participants update` command prints a confirmation line.
- With `--json`, an empty list uses the same JSON structure as a list with items. For example, `lk room list --json` prints `{"rooms": []}` instead of `{}`, and `lk egress list --json` prints `[]` instead of `null`.
- With `--verbose`, the SIP, ingress, and dispatch commands print their request to `stderr`, and `lk ingress list` stays a table instead of switching to JSON.

### Commands and options

Some commands and options are removed or changed:

- If a script calls `livekit-cli`, call `lk` instead. No install method creates the `livekit-cli` link anymore, and the Linux install script removes the link that an earlier version created.
- LiveKit CLI 3.0 removes the hyphenated commands, such as `lk create-room` and `lk list-rooms`. To find the replacements, see [Removed commands](#removed-commands).
- A SIP request file that sets the `media` field can't be combined with `--media-enc`, `--codecs`, or `--no-default-codecs`. Set the media in the file or with the options.

## Removed commands

LiveKit CLI 3.0 removes the hyphenated commands from `livekit-cli` 1.x, such as `lk create-room` and `lk list-rooms`. They were hidden from the help in 2.x, but they still ran. If a script calls one of them, use the command that replaced it:

| Removed | Use |
| --- | --- |
| `create-room` | `lk room create` |
| `list-rooms`, `list-room` | `lk room list` |
| `update-room-metadata` | `lk room update` |
| `join-room` | `lk room join` |
| `list-participants` | `lk room participants list` |
| `get-participant` | `lk room participants get` |
| `remove-participant` | `lk room participants remove` |
| `update-participant` | `lk room participants update` |
| `mute-track` | `lk room mute-track` |
| `update-subscriptions` | `lk room update-subscriptions` |
| `send-data` | `lk room send-data` |
| `create-token` | `lk token create` |
| `start-room-composite-egress` | `lk egress start --type room-composite` |
| `start-web-egress` | `lk egress start --type web` |
| `start-participant-egress` | `lk egress start --type participant` |
| `start-track-composite-egress` | `lk egress start --type track-composite` |
| `start-track-egress` | `lk egress start --type track` |
| `list-egress` | `lk egress list` |
| `stop-egress` | `lk egress stop` |
| `update-layout` | `lk egress update-layout` |
| `update-stream` | `lk egress update-stream` |
| `test-egress-template` | `lk egress test-template` |
| `create-ingress` | `lk ingress create` |
| `update-ingress` | `lk ingress update` |
| `list-ingress` | `lk ingress list` |
| `delete-ingress` | `lk ingress delete` |
| `list-sip-trunk` | `lk sip inbound list` or `lk sip outbound list` |
| `delete-sip-trunk` | `lk sip inbound delete` or `lk sip outbound delete` |
| `create-sip-dispatch-rule` | `lk sip dispatch create` |
| `list-sip-dispatch-rule` | `lk sip dispatch list` |
| `delete-sip-dispatch-rule` | `lk sip dispatch delete` |
| `create-sip-participant` | `lk sip participant create` |
| `load-test` | `lk perf load-test` |

Some commands also take different arguments. For example, `lk ingress delete` takes the ingress ID as an argument, and `delete-ingress` took `--id`. The new commands take a request file as an argument, and the old ones took `--request`. To see the arguments of a command, run `lk <command> --help`.

## Other changes

LiveKit CLI 3.0 also includes the following changes:

- The `lk cloud auth` command signs you in with your account. It doesn't need an interactive terminal. It prints the sign-in link, and the first time, it names the device after the host. To link a project with an API key as before, run `lk cloud auth --legacy-auth`.
- The `lk cloud auth --project` option sets your default project after you sign in.
- The `lk cloud auth --revoke` option signs you out. To revoke the API key of a project, run `lk cloud auth --revoke --legacy-auth`.
- Commands that need you to be signed in offer to sign you in.
- The `lk token create --valid-for` option fails for more than 24 hours when you're signed in. For a longer token, pass `--legacy-auth`.
- The `lk agent init` and `lk app create` commands let you skip the API key prompt.
- The CLI help lists the commands that need sign-in, even when nobody is signed in.
- The Go module path is `github.com/livekit/livekit-cli/v3`. This matters only if your code imports packages from the CLI.

To learn more about both authentication methods, see [Authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md).
