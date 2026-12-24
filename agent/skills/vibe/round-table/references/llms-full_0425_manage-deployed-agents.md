
## Manage deployed agents

## Overview

Use these commands to check on agents [deployed to LiveKit Cloud](https://docs.livekit.io/deploy/agents.md), stream logs, manage secrets, restart, and configure the embed widget. They resolve the project and agent like the [other deployment commands](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md#project-and-agent-identification), so commands that take `--id` default to the agent in `livekit.toml`. To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

## Status

Show the current status of an agent.

```shell
lk agent status [options] [working-dir]

```

Options for `status`:

- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--json` (alias `-j`): Output as JSON.

### Examples

```shell
lk agent status --id CA_MyAgentId

```

Example output, with one row per deployment:

```shell
Using default project [my-project]
Using agent [CA_MyAgentId]
┌──────────────┬─────────────┬────────────────┬─────────┬────────────┬──────────┬────────────┬─────────┬───────────┬──────────────────────┬──────────────────────┐
│ ID           │ Name        │ Version        │ Region  │ Deployment │ Status   │ CPU        │ Mem     │ Replicas  │ Deployed At          │ Last Observed        │
├──────────────┼─────────────┼────────────────┼─────────┼────────────┼──────────┼────────────┼─────────┼───────────┼──────────────────────┼──────────────────────┤
│ CA_MyAgentId │ steve-agent │ 20250809003117 │ us-east │ production │ Running  │ 0m / 2000m │ 0 / 4GB │ 1 / 1 / 1 │ 2025-08-09T00:31:48Z │ 2025-08-09T02:15:07Z │
│ CA_MyAgentId │ steve-agent │ 20250809010422 │ us-east │ staging    │ Sleeping │ 0m / 2000m │ 0 / 4GB │ 0 / 0 / 1 │ 2025-08-09T01:04:51Z │ 2025-08-09T02:15:07Z │
└──────────────┴─────────────┴────────────────┴─────────┴────────────┴──────────┴────────────┴─────────┴───────────┴──────────────────────┴──────────────────────┘

```

### Status values

#### Normal statuses

| Agent status | Description |
| --- | --- |
| Setting Up | Agent created; waiting for provisioning. |
| Building | Building images for a new version. |
| Running | Agent is running and serving users. |
| Updating | Agent is pending update. |
| Scheduling | Agent is being deployed. |
| Deleting | Agent is pending delete. |

#### Sleep

Agents on some plans scale down to zero instances. See [cold start](https://docs.livekit.io/deploy/agents/managing-deployments.md#cold-start).

| Agent status | Description |
| --- | --- |
| Sleeping | Agent has been scaled down. |
| Waking | Agent is scaling back up to serve a new user. |

#### Errors

| Agent status | Description |
| --- | --- |
| Error | Agent program exited with a non-zero error code. |
| CrashLoop | Agent pod is crash looping. |
| Disabled | Automatically disabled after a long error state. Deploy a new version to resolve. |
| Build Failed | Latest build failed. |
| Server Error | LiveKit Cloud infrastructure error. See the [Status page](https://status.livekit.io). |
| Deleted | Agent has been deleted. |
| Suspended | Project suspended for suspicious behavior. |

## List

List all deployed agents in the project.

```shell
lk agent list [options]

```

Options for `list`:

- `--id IDs`: Filter to one or more agent IDs. Repeatable.
- `--json` (alias `-j`): Output as JSON.

The command lists agents in the project from `livekit.toml`, or the [default project](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#set-default). To list another project, pass the global `--project PROJECT_NAME` option, for example `lk --project PROJECT_NAME agent list`.

### Examples

```shell
lk agent list

```

Example output:

```shell
Using default project [my-project]
┌─────────────────┬───────────────┬─────────┬─────────────────────┬────────────────┬──────────────────────┐
│ ID              │ Dispatch Name │ Regions │ Deployments         │ Version        │ Deployed At          │
├─────────────────┼───────────────┼─────────┼─────────────────────┼────────────────┼──────────────────────┤
│ CA_MyAgentId    │ steve-agent   │ us-east │ production,staging   │ 20250809003117 │ 2025-08-09T00:31:48Z │
└─────────────────┴───────────────┴─────────┴─────────────────────┴────────────────┴──────────────────────┘

```

## Logs

Stream an agent's [logs](https://docs.livekit.io/deploy/agents/logs.md).

```shell
lk agent logs [options] [working-dir]
# or
lk agent tail [options] [working-dir]

```

Options for `logs`/`tail`:

- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--log-type TYPE`: Log TYPE to retrieve. Valid values: deploy, build. Default: `deploy`.
- `--deployment NAME` (alias `-d`): NAME of the deployment. Defaults to production.
- `--version VERSION`: VERSION whose build log to print, as listed by lk agent versions, such as one whose build failed. With `--log-type` build (signed-in users only; not with an API key).

For more on `--deployment`, see [Deployments](https://docs.livekit.io/deploy/agents/deployments.md).

### Examples

Tail build logs from production:

```shell
lk agent logs --id CA_MyAgentId --log-type build

```

Tail deploy logs from the `staging` deployment:

```shell
lk agent logs --deployment staging

```

## Restart

Restart an agent's server pool without interrupting active sessions.

```shell
lk agent restart [options] [working-dir]

```

Options for `restart`:

- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--json` (alias `-j`): Output as JSON.

### Examples

```shell
lk agent restart --id CA_MyAgentId

```

## Update

Update the secrets of the agent in `livekit.toml`. Restarts the agent servers without interrupting active sessions. To target an agent by ID, use [`update-secrets`](#update-secrets).

```shell
lk agent update [options] [working-dir]

```

Options for `update`:

- `--secrets KEY=VALUE`: One or more KEY=VALUE secrets. Repeat the flag for each secret. Injected as environment variables into the agent. Takes precedence over `--secrets-file`.
- `--secrets-file FILE`: FILE containing secret KEY=VALUE pairs, one per line. Injected as environment variables into the agent.
- `--secret-mount FILE`: Path to a FILE to load as a file-mounted secret in the agent container.
- `--ignore-empty-secrets`: If set, will skip environment variables with empty values from secrets files instead of failing.
- `--json` (alias `-j`): Output as JSON.

For `--secret-mount`, see [File-mounted secrets](https://docs.livekit.io/deploy/agents/secrets.md#file-mounted-secrets).

### Examples

```shell
lk agent update --secrets OPENAI_API_KEY=sk-new

```

## Secrets

List an agent's [secret](https://docs.livekit.io/deploy/agents/secrets.md) names, without values.

```shell
lk agent secrets [options] [working-dir]

```

Options for `secrets`:

- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--json` (alias `-j`): Output as JSON.

### Examples

```shell
lk agent secrets --id CA_MyAgentId

```

Example output:

```shell
Using default project [my-project]
Using agent [CA_MyAgentId]
┌────────────────┬──────────────────────┬──────────────────────┐
│ Name           │ Created At           │ Updated At           │
├────────────────┼──────────────────────┼──────────────────────┤
│ OPENAI_API_KEY │ 2025-08-08T23:32:29Z │ 2025-08-09T00:31:10Z │
│ GOOGLE_API_KEY │ 2025-08-08T23:32:29Z │ 2025-08-09T00:31:10Z │
│ GROQ_API_KEY   │ 2025-08-08T23:32:29Z │ 2025-08-09T00:31:10Z │
└────────────────┴──────────────────────┴──────────────────────┘

```

## Update secrets

Update an agent's secrets and restart it.

```shell
lk agent update-secrets [options] [working-dir]

```

Options for `update-secrets`:

- `--secrets KEY=VALUE`: One or more KEY=VALUE secrets. Repeat the flag for each secret. Injected as environment variables into the agent. Takes precedence over `--secrets-file`.
- `--secrets-file FILE`: FILE containing secret KEY=VALUE pairs, one per line. Injected as environment variables into the agent.
- `--secret-mount FILE`: Path to a FILE to load as a file-mounted secret in the agent container.
- `--ignore-empty-secrets`: If set, will skip environment variables with empty values from secrets files instead of failing.
- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--overwrite`: Replace all of the agent's existing secrets with the ones given, instead of adding to and updating them. Asks for confirmation unless `--yes`.
- `--json` (alias `-j`): Output as JSON.

With `--overwrite`, the CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option.

For `--secret-mount`, see [File-mounted secrets](https://docs.livekit.io/deploy/agents/secrets.md#file-mounted-secrets).

### Examples

Add or update the secrets in a file, keeping the agent's other secrets:

```shell
lk agent update-secrets --id CA_MyAgentId \
  --secrets-file ./secrets.env

```

Replace all of the agent's secrets with only `OPENAI_API_KEY`:

```shell
lk agent update-secrets --id CA_MyAgentId \
  --secrets OPENAI_API_KEY=sk-xxx \
  --overwrite

```

## Embed widget

The [Agent Embed Widget](https://docs.livekit.io/agents/start/embed.md) lets visitors to your website talk to your agent. Use the `lk agent embed` commands to turn the widget on or off, set the websites where it can load, and change how it looks. You can also change these settings in the LiveKit Cloud dashboard.

These commands require LiveKit CLI `v3.0.0` or later. They run only when you're [signed in](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), not with an API key.

### Get widget settings

Print the widget settings of an agent. When the widget is on and has an allowed origin, the command also prints the script tag to paste into your pages. An agent with no saved settings shows the default settings, with the widget off.

```shell
lk agent embed get [options] [working-dir]

```

Options for `embed get`:

- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--json` (alias `-j`): Output as JSON.

### Update widget settings

Change the widget settings that you pass. The other settings keep their values. To change the settings, you need the Write role on the project.

```shell
lk agent embed update [options] [working-dir]

```

Options for `embed update`:

- `--id ID`: Agent ID. If unset, uses the ID in livekit.toml; without that file, the CLI prompts you to choose an agent.
- `--json` (alias `-j`): Output as JSON.
- `--enabled`: Load the widget on the allowed origins. lk asks first; `--yes` skips the question. To stop the widget, pass `--enabled=false`.
- `--chat`: Let a visitor send text messages to the agent.
- `--camera`: Let a visitor share their camera with the agent. Agent Builder agents don't support it.
- `--screen-share`: Let a visitor share their screen with the agent. Agent Builder agents don't support it.
- `--allowed-origins ORIGINS`: ORIGINS where the widget can load, such as https://example.com,https://*.example.com. They replace the whole list. lk asks first; `--yes` skips the question.
- `--theme THEME`: Color THEME of the widget: system, light or dark.
- `--color COLOR`: Accent COLOR of the widget, as a hex color such as #002cf2. Pass "" to remove it.
- `--logo-url URL`: URL of a logo image that the widget shows. Pass "" to remove it.

When the widget is on, any visitor to a site on an allowed origin can talk to the agent without credentials, and the sessions count toward the usage of your project. For this reason, the CLI asks you to confirm before it turns on the widget or replaces the allowed origins. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option.

An origin is `http://` or `https://` followed by a host and an optional port, with no path, such as `https://example.com:8443`. A wildcard can replace only the first part of the host, such as `https://*.example.com`. To learn more, see [Allowed origins](https://docs.livekit.io/agents/start/embed.md#allowed-origins).

To turn off the widget, pass `--enabled=false`. When you delete an agent, LiveKit keeps its widget settings.

#### Examples

Turn on the widget for one website:

```shell
lk agent embed update --enabled --allowed-origins https://example.com

```

Change how the widget looks, and let visitors send text messages:

```shell
lk agent embed update --theme dark --color "#002cf2" --chat

```
