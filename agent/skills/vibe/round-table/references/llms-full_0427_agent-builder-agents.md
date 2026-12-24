
## Agent Builder agents

## Overview

Use the `lk agent builder` commands to manage [Agent Builder](https://docs.livekit.io/agents/start/builder.md) agents from the terminal. These are the agents that you build in the Agent Builder in the LiveKit Cloud dashboard. LiveKit Cloud runs them from a configuration. You don't write or deploy code.

These commands require LiveKit CLI `v3.0.0` or later. They run only when you're [signed in](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), not with an API key. The commands use the project from the `--project` option or your [default project](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#set-default). To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

## Agent IDs

The `AGENT_ID` argument is the Agent Builder agent ID, which starts with `AB_`. The `list` command prints it, and the dashboard shows it. It isn't the LiveKit Cloud agent ID (`CA_`) that the other `lk agent` commands take.

## Configurations and versions

A configuration is a JSON object that holds the agent's instructions, models, actions, and other [features](https://docs.livekit.io/agents/start/builder.md#agent-features). To change a configuration, save it with `get`, edit it, and pass it to `update`:

```shell
lk agent builder get AB_MyAgentId --json | jq .config > config.json
lk agent builder update AB_MyAgentId --config-file config.json

```

Each update makes a new version. The running agent changes only when you deploy it. To roll back, deploy an earlier version.

If your role can't update the agent, the configuration shows its header values as `********`. The `create` and `update` commands refuse a configuration that holds `********`. Replace each with its value before you pass the configuration back.

## List agents

List the Agent Builder agents in the project.

```shell
lk agent builder list [--limit N] [--cursor CURSOR]

```

Options for `builder list`:

- `--limit VALUE`: Maximum number of items to return.
- `--cursor CURSOR`: Page CURSOR from a prior `--json` listing.
- `--json` (alias `-j`): Output as JSON.

## Get an agent

Get an Agent Builder agent. To include its configuration, pass `--json`.

```shell
lk agent builder get AGENT_ID

```

Options for `builder get`:

- `--json` (alias `-j`): Output as JSON.

## Create an agent

Create an Agent Builder agent. The agent doesn't run until you [deploy](#deploy) it.

```shell
lk agent builder create --name NAME [--config-file FILE]

```

Options for `builder create`:

- `--name NAME`: NAME the agent registers under, which dispatches use. Required.
- `--config-file FILE`: FILE that holds the configuration, a JSON object, or - to read it from stdin.
- `--json` (alias `-j`): Output as JSON.

For how dispatches use the name, see [Agent name](https://docs.livekit.io/agents/start/builder.md#agent-name).

### Examples

Create an agent from a configuration file:

```shell
lk agent builder create --name support-agent --config-file config.json

```

## Update an agent

Replace an Agent Builder agent's configuration, rename it, or both. Pass `--config-file`, `--name`, or both options. The update makes a new version, and the running agent keeps its old configuration and name until you [deploy](#deploy).

```shell
lk agent builder update AGENT_ID [--config-file FILE] [--name NAME]

```

Options for `builder update`:

- `--name NAME`: New NAME. The running agent keeps its old name until you deploy.
- `--config-file FILE`: FILE that holds the configuration, a JSON object, or - to read it from stdin.
- `--json` (alias `-j`): Output as JSON.

## Deploy an agent

Deploy the agent's current configuration, or deploy an earlier version to roll back. To find version IDs, use the [`versions` command](#versions).

```shell
lk agent builder deploy AGENT_ID [--version VERSION_ID] [--wait]

```

Options for `builder deploy`:

- `--version VERSION_ID`: VERSION_ID, as listed by lk agent builder versions. If unset, the current version.
- `--wait`: Wait until the agent runs, or its deployment fails, for up to 15m0s.
- `--json` (alias `-j`): Output as JSON.

With `--wait`, the command waits until the agent runs or the deployment fails, for up to 15 minutes. The wait also ends when the agent is idle. An agent is idle when no dispatch is running it, and the next dispatch starts it.

### Examples

Deploy the current configuration and wait for it to run:

```shell
lk agent builder deploy AB_MyAgentId --wait

```

Roll back to an earlier version:

```shell
lk agent builder deploy AB_MyAgentId --version VERSION_ID

```

## List versions

List the versions of an Agent Builder agent, newest first.

```shell
lk agent builder versions AGENT_ID [--limit N] [--cursor CURSOR]

```

Options for `builder versions`:

- `--limit VALUE`: Maximum number of items to return.
- `--cursor CURSOR`: Page CURSOR from a prior `--json` listing.
- `--json` (alias `-j`): Output as JSON.

## Update secrets

Set or remove an Agent Builder agent's [secrets](https://docs.livekit.io/agents/start/builder.md#secrets). The command sets the secrets that you pass and removes the secrets that `--remove` names. The agent's other secrets keep their values. The update doesn't make a version or deploy, but the agent restarts to read the new values.

```shell
lk agent builder update-secrets AGENT_ID [--secrets KEY=VALUE ...] [--secrets-file FILE] [--remove NAME ...]

```

Options for `builder update-secrets`:

- `--secrets KEY=VALUE`: One or more KEY=VALUE secrets. Repeat the flag for each secret. Injected as environment variables into the agent. Takes precedence over `--secrets-file`.
- `--secrets-file FILE`: FILE containing secret KEY=VALUE pairs, one per line. Injected as environment variables into the agent.
- `--ignore-empty-secrets`: If set, will skip environment variables with empty values from secrets files instead of failing.
- `--remove NAME`: NAME of a secret to remove. Repeat the flag for each secret.
- `--json` (alias `-j`): Output as JSON.

### Examples

Set one secret and remove another:

```shell
lk agent builder update-secrets AB_MyAgentId \
  --secrets CRM_API_KEY=sk_live_xxxxxxxx \
  --remove OLD_API_KEY

```

## Download agent code

Download the Python code that LiveKit generates from a version of an Agent Builder agent. Use the code to run and change the agent yourself. The zip file holds `src/agent.py`, `pyproject.toml`, `.env.example`, a `Dockerfile`, and project docs. To learn more, see [Convert to code](https://docs.livekit.io/agents/start/builder.md#convert-to-code).

```shell
lk agent builder download AGENT_ID [--version VERSION_ID] [--output FILE | --unzip DIR]

```

Options for `builder download`:

- `--version VERSION_ID`: VERSION_ID, as listed by lk agent builder versions. If unset, the current version.
- `--output FILE`: FILE to write the zip to. If unset, the name the server suggests, which must not exist yet.
- `--unzip DIR`: Unpack the zip into DIR, which must be empty or not exist, instead of writing it.

The code holds every header value in the configuration. For this reason, you need a role that can update the agent, and the CLI writes the files so that only you can read them.

### Examples

Unpack the current version into a new directory:

```shell
lk agent builder download AB_MyAgentId --unzip ./support-agent

```

## Delete an agent

Delete an Agent Builder agent, with its versions and its deployment. You can't undo a delete. The CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option.

```shell
lk agent builder delete AGENT_ID

```

Options for `builder delete`:

- `--json` (alias `-j`): Output as JSON.
