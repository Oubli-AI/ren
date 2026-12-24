
## Projects

## Overview

Use the `lk project` commands to manage projects. With [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), the commands work with the projects in your LiveKit Cloud account. With the `--legacy-auth` option, they work with the projects in your CLI configuration, which you add with `lk cloud auth --legacy-auth` or [`lk project add`](#add).

The commands for LiveKit Cloud projects, members, API keys, and webhooks require LiveKit CLI `v3.0.0` or later. To update the CLI, see [Updates](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#updates).

Other CLI commands use the project that you name with the `--project` option. If you don't name one, they use your [default project](#set-default). To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

## LiveKit Cloud projects

These commands, and the `key`, `member`, `invite`, and `webhook` subcommands in the sections that follow, need [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth). Sign in with `lk cloud auth`. What you can do depends on your [role](https://docs.livekit.io/reference/api.md#roles) in the project.

### Get

Get the details of a project.

```shell
lk project get PROJECT_ID

```

Options for `get`:

- `--json` (alias `-j`): Output as JSON.

### Create

Create a project.

```shell
lk project create PROJECT_NAME [--private] [--pinned-regions REGIONS] ...

```

Options for `create`:

- `--project-subdomain SUBDOMAIN`: Project SUBDOMAIN (on create, generated from the name when not given).
- `--custom-domain DOMAIN`: Custom DOMAIN for the project.
- `--private`: Make the project private, visible only to you until you add members.
- `--discoverable-by-domain`: Let users with your email domain find the project.
- `--joinable-by-domain`: Let users with your email domain join the project.
- `--analytics`: Collect analytics for the project.
- `--auto-create`: Create rooms automatically when a participant joins.
- `--remote-unmute`: Let admins unmute remote participants.
- `--egress-auto-retry`: Retry failed egress automatically.
- `--egress-backup-storage`: Use backup storage for egress uploads.
- `--inference-region-restriction`: Restrict LiveKit Inference to the project's region.
- `--user-data-recording`: Record traces, transcripts, and audio for agent observability.
- `--user-data-training`: Allow session data to be used for model training.
- `--require-explicit-dispatch`: Dispatch agents only when explicitly requested.
- `--sfu-allow-pause`: Allow the SFU to pause video tracks.
- `--pii-redaction`: Redact PII from transcripts.
- `--token-endpoint`: Enable the project's token endpoint.
- `--pii-redaction-categories CATEGORIES`: PII CATEGORIES to redact, such as ssn,credit-card,email-address (with `--pii-redaction` and none stored, the defaults apply).
- `--codecs CODECS`: Enabled CODECS, such as video/VP8,audio/opus.
- `--pinned-regions REGIONS`: SFU REGIONS to pin the project to, such as us (on update, pass "" to clear).
- `--user-data-region REGION`: REGION where session data is stored, such as us; cannot be changed later.
- `--json` (alias `-j`): Output as JSON.

Set the data region with `--user-data-region` when you create the project. You can't change it later. [Agent observability](https://docs.livekit.io/testing/observability/insights.md) is on unless you pass `--user-data-recording=false`.

#### Examples

Create a project that stores its session data for [Agent insights](https://docs.livekit.io/reference/developer-tools/livekit-cli/analytics.md#observability) in the US:

```shell
lk project create my-project --user-data-region us

```

### Update

Rename a project or change its settings. The command changes only the settings you pass. To turn a setting off, pass `false`, such as `--user-data-recording=false`.

```shell
lk project update PROJECT_ID [--name NEW_NAME] [--analytics=false] ...

```

Options for `update`:

- `--name NAME`: New project NAME.
- `--project-subdomain SUBDOMAIN`: Project SUBDOMAIN (on create, generated from the name when not given).
- `--custom-domain DOMAIN`: Custom DOMAIN for the project.
- `--discoverable-by-domain`: Let users with your email domain find the project.
- `--joinable-by-domain`: Let users with your email domain join the project.
- `--analytics`: Collect analytics for the project.
- `--auto-create`: Create rooms automatically when a participant joins.
- `--remote-unmute`: Let admins unmute remote participants.
- `--egress-auto-retry`: Retry failed egress automatically.
- `--egress-backup-storage`: Use backup storage for egress uploads.
- `--inference-region-restriction`: Restrict LiveKit Inference to the project's region.
- `--user-data-recording`: Record traces, transcripts, and audio for agent observability.
- `--user-data-training`: Allow session data to be used for model training.
- `--require-explicit-dispatch`: Dispatch agents only when explicitly requested.
- `--sfu-allow-pause`: Allow the SFU to pause video tracks.
- `--pii-redaction`: Redact PII from transcripts.
- `--token-endpoint`: Enable the project's token endpoint.
- `--pii-redaction-categories CATEGORIES`: PII CATEGORIES to redact, such as ssn,credit-card,email-address (with `--pii-redaction` and none stored, the defaults apply).
- `--codecs CODECS`: Enabled CODECS, such as video/VP8,audio/opus.
- `--pinned-regions REGIONS`: SFU REGIONS to pin the project to, such as us (on update, pass "" to clear).
- `--json` (alias `-j`): Output as JSON.

#### Examples

Turn on agent observability and PII redaction for an existing project:

```shell
lk project update my-project --user-data-recording --pii-redaction

```

### Delete

Delete a project. The command doesn't use your default project: name the project to delete, or pick it from the list. The CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option. With `--yes`, or when stdin isn't a terminal, the CLI doesn't show the list. If you don't name a project, it then picks your only project, or fails if you have more than one.

```shell
lk project delete PROJECT_ID

```

Options for `delete`:

- `--json` (alias `-j`): Output as JSON.

> 🔥 **Deleting is permanent**
> 
> You can't undo a project delete.

## API keys

An API key and its secret give full access to one project. Use them to sign [access tokens](https://docs.livekit.io/frontends/reference/tokens-grants.md) on your server. To learn more about key types, see [API keys](https://docs.livekit.io/reference/api/projects/keys.md).

### List

List the API keys for a project.

```shell
lk project key list [--mine] [--include-agent-keys] --project PROJECT

```

Options for `key list`:

- `--mine`: Only list keys owned by you.
- `--include-agent-keys`: Include keys created for cloud agents.
- `--json` (alias `-j`): Output as JSON.

### Create

Create an API key. The CLI prints the secret only once, so store it when you create the key.

A key you create belongs to you, and LiveKit Cloud revokes it when you lose access to the project. Add `--service-account` to create a key that belongs to the project instead. Use a service account key for servers and agents that must keep working after the person who created the key leaves the project.

```shell
lk project key create [--description TEXT] [--service-account] --project PROJECT

```

Options for `key create`:

- `--description DESCRIPTION`: Human-readable DESCRIPTION for the key.
- `--service-account`: Create a project-owned key that is not tied to your user.
- `--json` (alias `-j`): Output as JSON.

#### Examples

Create a service account key for a production token server:

```shell
lk project key create --service-account --description "Production token server" --project my-project

```

### Delete

Delete an API key. Anything that uses it stops working. The CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option.

```shell
lk project key delete API_KEY --project PROJECT

```

Options for `key delete`:

- `--json` (alias `-j`): Output as JSON.

## Members

A project member is a user with the `read`, `write`, or `admin` role on the project. To assign the `read` or `write` role, the project must be on the Scale or Enterprise plan. To learn more, see [Project members](https://docs.livekit.io/reference/api/projects/members.md) and [Roles](https://docs.livekit.io/reference/api.md#roles).

To find a user ID, run [`lk project member list`](#member-list).

### List

```shell
lk project member list --project PROJECT

```

Options for `member list`:

- `--json` (alias `-j`): Output as JSON.

### Get

```shell
lk project member get USER_ID --project PROJECT

```

Options for `member get`:

- `--json` (alias `-j`): Output as JSON.

### Update

Change a member's role.

```shell
lk project member update USER_ID --role ROLE --project PROJECT

```

Options for `member update`:

- `--role ROLE`: Access ROLE: one of read, write, admin. Required.
- `--json` (alias `-j`): Output as JSON.

### Remove

Remove a member. This also deletes the API keys they own. The CLI asks you to confirm. When the member owns keys, it tells you how many and asks again. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option. The CLI refuses a removal that leaves any project with no API key, and removes no one.

```shell
lk project member remove USER_ID --project PROJECT

```

Options for `member remove`:

- `--json` (alias `-j`): Output as JSON.

## Users

A user is a LiveKit Cloud account. Use the `lk user` commands to find the ID and email address of a user in your projects. To change a user's role in a project, use the [member commands](#members). To learn more, see [Users](https://docs.livekit.io/reference/api/users.md).

These commands require LiveKit CLI `v3.0.0` or later. They run only when you're [signed in](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), not with an API key.

### List

List the users of a project. The command uses the project from the `--project` option or your [default project](#set-default). You need the Read role on the project.

```shell
lk user list --project PROJECT | --workspace WORKSPACE

```

Options for `list`:

- `--workspace NAME`: NAME, alias, or ID of the LiveKit Cloud workspace.
- `--limit VALUE`: Maximum number of items to return.
- `--cursor CURSOR`: Page CURSOR from a prior `--json` listing.
- `--json` (alias `-j`): Output as JSON.

### Get

Get a user by ID. You can get only the users who share a project with you.

```shell
lk user get USER_ID

```

Options for `get`:

- `--json` (alias `-j`): Output as JSON.

## Invites

Invite someone to a project by email, even if they don't have a LiveKit Cloud account yet. The invite has a token that they use to accept or decline it. They become a member when they accept.

### List

List the pending invites for a project.

```shell
lk project invite list --project PROJECT

```

Options for `invite list`:

- `--json` (alias `-j`): Output as JSON.

### Get

Get an invite from its token.

```shell
lk project invite get INVITE_TOKEN

```

Options for `invite get`:

- `--json` (alias `-j`): Output as JSON.

### Create

```shell
lk project invite create EMAIL --role ROLE --project PROJECT

```

Options for `invite create`:

- `--role ROLE`: Access ROLE: one of read, write, admin. Required.
- `--json` (alias `-j`): Output as JSON.

#### Examples

Invite a teammate with the `admin` role:

```shell
lk project invite create teammate@example.com --role admin --project my-project

```

### Update

Change the role in a pending invite.

```shell
lk project invite update EMAIL --role ROLE --project PROJECT

```

Options for `invite update`:

- `--role ROLE`: Access ROLE: one of read, write, admin. Required.
- `--json` (alias `-j`): Output as JSON.

### Delete

Cancel a pending invite.

```shell
lk project invite delete EMAIL --project PROJECT

```

Options for `invite delete`:

- `--json` (alias `-j`): Output as JSON.

### Answer

Accept an invite you received, or decline it with `--decline`.

```shell
lk project invite answer INVITE_TOKEN [--decline]

```

Options for `invite answer`:

- `--decline`: Decline the invite instead of accepting it.
- `--json` (alias `-j`): Output as JSON.

## Webhooks

A webhook sends the room, participant, track, egress, and ingress events of a project to a URL. For the events, see [Webhooks](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md).

### List

```shell
lk project webhook list --project PROJECT

```

Options for `webhook list`:

- `--json` (alias `-j`): Output as JSON.

### Events

List the events a webhook can subscribe to. Use these names with `--include-event`, `--exclude-event`, and `--event`.

```shell
lk project webhook events --project PROJECT

```

Options for `webhook events`:

- `--json` (alias `-j`): Output as JSON.

### Create

Create a webhook. Without `--include-event` or `--exclude-event`, it gets every event.

```shell
lk project webhook create URL [--name NAME] [--signing-key API_KEY] [--include-event EVENT...] [--exclude-event EVENT...] --project PROJECT

```

Options for `webhook create`:

- `--name NAME`: Human-readable NAME for the webhook.
- `--signing-key API_KEY`: API_KEY of this project whose secret signs deliveries.
- `--include-event EVENT`: Only deliver EVENT (repeatable; see `lk project webhook events`).
- `--exclude-event EVENT`: Never deliver EVENT (repeatable; see `lk project webhook events`).
- `--json` (alias `-j`): Output as JSON.

#### Examples

Send only room events to a URL:

```shell
lk project webhook create https://example.com/livekit/webhook \
  --name "Room events" \
  --include-event room_started \
  --include-event room_finished \
  --project my-project

```

### Update

Change a webhook. `--include-event` and `--exclude-event` replace the whole event filter, so pass every event that you want to keep. To clear the filter, pass `--all-events`.

```shell
lk project webhook update WEBHOOK_ID [--name NAME] [--url URL] [--signing-key API_KEY] [--include-event EVENT...] [--exclude-event EVENT...] [--all-events] --project PROJECT

```

Options for `webhook update`:

- `--name NAME`: Human-readable NAME for the webhook.
- `--url URL`: http(s) URL deliveries are POSTed to.
- `--signing-key API_KEY`: API_KEY of this project whose secret signs deliveries.
- `--include-event EVENT`: Only deliver EVENT (repeatable; see `lk project webhook events`).
- `--exclude-event EVENT`: Never deliver EVENT (repeatable; see `lk project webhook events`).
- `--all-events`: Clear the event filter so every event is delivered.
- `--json` (alias `-j`): Output as JSON.

### Test

Send an event with sample data to a webhook. The CLI sends the event even when the event filter of the webhook excludes it.

```shell
lk project webhook test WEBHOOK_ID --event EVENT --project PROJECT

```

Options for `webhook test`:

- `--event EVENT`: EVENT to send with sample data, regardless of the webhook's filter (see `lk project webhook events`). Required.
- `--json` (alias `-j`): Output as JSON.

#### Examples

Send a sample `room_started` event:

```shell
lk project webhook test WEBHOOK_ID --event room_started --project my-project

```

### Delete

Delete a webhook. The CLI asks you to confirm. When it can't ask, such as in CI, the command fails unless you pass the global `--yes` option.

```shell
lk project webhook delete WEBHOOK_ID --project PROJECT

```

Options for `webhook delete`:

- `--json` (alias `-j`): Output as JSON.

## Configured projects

Use these commands to manage the projects in your CLI configuration. With API key authentication, other commands use these projects.

### Add

Add a project to your CLI configuration: a name, plus the URL, API key, and API secret of a LiveKit Cloud project or a self-hosted server.

With [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth), you don't need to add LiveKit Cloud projects. To link a LiveKit Cloud project with an API key, use [`lk cloud auth --legacy-auth`](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#api-key-auth).

```shell
lk project add [options] [PROJECT_NAME]

```

Options for `add`:

- `--url URL`: WebSocket URL of the LiveKit server. If unset, the CLI asks for it. Required in non-interactive mode.
- `--api-key KEY`: Project API KEY. If unset, the CLI asks for it. Required in non-interactive mode.
- `--api-secret SECRET`: Project API SECRET. If unset, the CLI asks for it. Required in non-interactive mode.
- `--default`: Set this project as the default.

`PROJECT_NAME` must be unique in your CLI instance. The first project you add becomes the default. When you add another project interactively without `--default`, the CLI asks whether to make it the default.

#### Examples

Add a self-hosted project and set it as default:

```shell
lk project add dev-local \
  --url http://localhost:7880 \
  --api-key <my-api-key> \
  --api-secret <my-api-secret> \
  --default

```

### List

List every LiveKit Cloud project that your account can access. With `--legacy-auth`, list the projects in your CLI configuration instead.

```shell
lk project list [options]

```

Options for `list`:

- `--json` (alias `-j`): Output as JSON, including each project's API key and secret.

#### Examples

Human-readable output (current default is marked with `*`):

```shell
lk project list

```

Example output:

```shell
┌──────────────┬────────────┬───────────────────────────────────────┬───────────────┐
│ Name         │ Project ID │ URL                                   │ API Key       │
├──────────────┼────────────┼───────────────────────────────────────┼───────────────┤
│   dev-local  │            │ http://localhost:7880                 │ APIxxxxxxxxxx │
│   staging    │ p_abc123   │ wss://staging-abc123.livekit.cloud    │ APIyyyyyyyyyy │
│ * production │ p_xyz789   │ wss://production-xyz789.livekit.cloud │ APIzzzzzzzzzz │
└──────────────┴────────────┴───────────────────────────────────────┴───────────────┘

```

To print the projects as JSON, pass `--json`. For the projects in your CLI configuration, the output includes each API key and secret. With user authentication, it has no credentials.

### Remove

Remove an existing project from your local CLI configuration. This doesn't affect the project in LiveKit Cloud.

For LiveKit Cloud projects linked with an API key, use [`lk cloud auth --revoke --legacy-auth`](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#cloud-auth-revoke) to revoke the API keys and remove the project from the CLI.

```shell
lk project remove PROJECT_NAME

```

#### Examples

Remove a project from your CLI configuration:

```shell
lk project remove dev-local

```

### Set default

Set a project as the default to use with other commands. Both [authentication methods](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md) share one default project, so a change applies to both. If you're signed in and set a default project that has no API key in your CLI configuration, commands that use an API key have no default project. Pass `--project` to them. With user authentication, you can pass the ID, name, or alias of any LiveKit Cloud project that your account can access, including one that isn't in your configuration.

```shell
lk project set-default PROJECT_NAME

```

#### Examples

Make `production` the default project:

```shell
lk project set-default production

```
