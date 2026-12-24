
## Benchmarking LiveKit

## Overview

LiveKit agents can run locally, on your own infrastructure, or on LiveKit Cloud. To compare LiveKit with other voice agent platforms, deploy a LiveKit starter project to LiveKit Cloud and run the benchmark over WebRTC.

## Configure your agent

Follow the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md) to create and deploy a starter project. Update the agent's instructions and tools for your scenarios. Keep the starter project's audio pipeline, including LiveKit Inference, turn detection, and noise cancellation.

Choose a [deployment region](https://docs.livekit.io/deploy/admin/regions/endpoints.md#agent-deployments) near your test caller. Before a large run, review the [quotas and limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md) for your plan.

## Measure response latency

Measure response latency from the end of the caller's speech to the start of the reply in the audio the caller receives. Measure greeting latency separately, from the time the session connects to the first audio the caller hears.

To measure a LiveKit agent, run an [audio simulation](https://docs.livekit.io/testing/simulations.md#audio-simulations) against your [deployed agent](https://docs.livekit.io/testing/simulations.md#run-against-a-live-agent). The dashboard and [JSON export](https://docs.livekit.io/testing/simulations.md#export-a-run) include caller-side latency. To see where the agent spent time during a turn, open the session in [Agent insights](https://docs.livekit.io/testing/observability/insights.md).

## Phone benchmarks

If your users dial in, run a separate benchmark over the phone. Phone calls include latency from the carrier and SIP path. Report phone and WebRTC results separately.

To receive test calls on LiveKit Cloud, assign a [LiveKit phone number](https://docs.livekit.io/telephony/start/phone-numbers.md#setup) to a dispatch rule for your agent. Place test calls through the same [outbound SIP trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md) for each platform.

## Report results

Use the same scenarios, transport, and caller-side measurement on each platform. Run each scenario more than once. Report the p50, p95, and p99 response latencies and the number of turns measured for each scenario.

Use the outcome to measure task success. If a scenario asks the agent to book a room, look for the reservation in the booking system after the call. To score on outcomes, see [Grade on the final state](https://docs.livekit.io/testing/simulations.md#grade-on-final-state).

If you publish results, include the agent code and configuration for each platform. Record the transport, caller location, and agent region.

---

### LiveKit Cloud API

---

## LiveKit Cloud API

## Overview

The LiveKit Cloud API lets you manage LiveKit Cloud resources over HTTP from your own tooling or coding agents. Use it to create and configure projects, manage members and API keys, register webhooks, and mint access tokens. You can also deploy and manage agents, set up telephony, read session data, logs, and agent insights, and run agent simulations.

To control rooms and the agents in them, use the [Room service API](https://docs.livekit.io/reference/other/roomservice-api.md) and the other [server APIs](https://docs.livekit.io/reference.md#server-apis), which cover agent dispatch, recording, and ingress.

The base URL is `https://api.livekit.cloud` and every path starts with `/v0`. The API serves its own [OpenAPI 3.1 spec](#openapi).

> 🔥 **The API can change**
> 
> The LiveKit Cloud API is at version `v0`. Until `v1`, endpoints, fields, and behavior can change in ways that break existing code. To learn more, see [Versioning](#versioning).

> 💡 **Use the LiveKit CLI**
> 
> The recommended way to use the LiveKit Cloud API is through the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md). The CLI signs you in, sends the session token, and maps most resources to an `lk` command. To learn more, see [Resources](#resources).
> 
> You can also call the endpoints directly with your session token, as this page describes, or connect an AI assistant to the [LiveKit Cloud MCP server](#mcp).

### OpenAPI spec

Download the spec:

```shell
curl https://api.livekit.cloud/v0/openapi -o openapi.yaml

```

### Versioning

The Cloud API stays at version `v0` until its design is stable. Until then:

- New endpoints, fields, and enum values can appear at any time. Make sure your client ignores fields and enum values that it doesn't recognize.
- Endpoints, fields, and behavior can change or be removed. A behavior change can break your code even when the request and response formats stay the same.

A stable `v1` comes later.

To keep up with changes, use the [MCP server](#mcp) or the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md) instead of calling the endpoints directly. The MCP server always uses the current API, and so does the CLI when you keep it up to date. If you call the endpoints directly, watch for changes while the API is at `v0`.

## Use with AI assistants (MCP)

LiveKit Cloud runs a [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server that makes the LiveKit Cloud API available as tools to AI assistants and coding agents. Ask the assistant to read the transcript and logs of a call, check simulation results, or manage projects, members, and webhooks.

The server URL is:

```text
https://api.livekit.cloud/mcp

```

### Connect

In ChatGPT, add the [LiveKit plugin](https://chatgpt.com/plugins/plugin_asdk_app_6afcd639c338819189e4caf0b3d6563a) from the plugin directory. It includes the server.

In Claude, add the server URL as a custom connector. The [LiveKit plugin](https://docs.livekit.io/reference/developer-tools/agent-skills.md#installation) for Claude Code includes the server.

To add the server without the plugin to Claude Code:

```shell
claude mcp add --transport http livekit https://api.livekit.cloud/mcp

```

To add it to Codex:

```shell
codex mcp add --url https://api.livekit.cloud/mcp livekit

```

### Permissions

The first time your assistant uses the server, it opens a LiveKit sign-in page. Sign in with your LiveKit Cloud account and approve the app. The server acts as you. It checks each request against your [role](#roles) in the project, and each request counts toward the project [rate limit](#rate-limits).

The server asks you to confirm before it runs a tool that deletes resources, costs money, or can't be undone. The server doesn't return API key secrets. To write an API key to the environment file for your app, use the LiveKit CLI:

```shell
lk app env --write

```

### Workspace controls

MCP access is on for every project by default. On the Enterprise plan, workspace admins control it in the workspace settings in LiveKit Cloud, under **MCP clients**. Turn off **Allow MCP access** to block the MCP server for every project in the workspace, or turn on **Only allow approved clients** to allow only the apps you approve. On other plans, to turn off MCP access, [contact LiveKit Support](https://cloud.livekit.io).

## Authentication

Every endpoint in this reference authenticates as a LiveKit user with a session token, sent as a bearer token:

```text
Authorization: Bearer <token>

```

A session token identifies a user, not a project. It isn't the API key and secret you use to sign [room access tokens](https://docs.livekit.io/frontends/reference/tokens-grants.md).

### Sign in

Get a session token with the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md):

```shell
lk cloud auth

```

The command asks for a device name, opens a browser page for you to confirm, then stores the token in `~/.livekit/cli-config.yaml`.

A session lasts about 30 days and doesn't refresh, so run the command again when one expires.

Because a session belongs to a person and renews in a browser, the API fits one-off tasks, your own scripts, and coding agents that act for you. Automation that runs without a person present can't renew a session.

After you sign in, each `lk` command that calls the API uses your session.

### Use a token in a script

Read the stored token and send it as the bearer token:

```shell
export LIVEKIT_SESSION_TOKEN=$(grep -m1 session_token ~/.livekit/cli-config.yaml | awk '{print $2}')

curl "https://api.livekit.cloud/v0/users/me" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

If the file holds tokens for more than one account, the command reads the first one.

The response:

```json
{
  "user": {
    "id": "LIYM4YkVTydCfM4Jm1kXpq",
    "email": "sam@example.com",
    "createdAt": "2025-11-03T09:12:44Z"
  }
}

```

A request with no token, or with an expired token, returns `401` and a `WWW-Authenticate: Bearer realm="public-api"` header.

### Roles

The API checks each request against your role in the project named in the request path. When your role doesn't permit the operation, the API returns `403`. When you aren't a member of the project at all, it returns `404`.

Each role has a name, which a request sends and a response returns:

| Value | Role | Can |
| --- | --- | --- |
| `ROLE_READ` | Read | View resources, except API keys, session observability data, and SIP call PCAPs. Create tokens with inference grants. |
| `ROLE_WRITE` | Write | Everything Read can do. Also create tokens with room grants, and change the webhooks and simulations in a project. |
| `ROLE_ADMIN` | Admin | Everything Write can do. Also change or delete projects and members, manage API keys, read session observability data, and download SIP call PCAPs. |

A request that sets any other role returns `400`. A pending invitee has no access until they accept the invite. A project member list shows a pending invitee with the role of the invite and `pending` set to `true`.

To assign the Read or Write role, the project must be on the Scale or Enterprise plan, which include role-based access control. On other plans, a request that assigns either role returns `403`. Admin invites work on every plan. To compare plans, see [Pricing](https://livekit.com/pricing).

## Making requests

Endpoints are resource-oriented. The path identifies the resource, and the HTTP method identifies the operation. Operations that aren't create, read, update, or delete use a custom verb after a colon, such as `POST /v0/project-invites/{inviteToken}:answer`.

Request and response bodies are JSON, with `camelCase` field names. The API sends a 64-bit integer as a string, and a timestamp as an RFC 3339 string such as `2026-01-15T01:30:15Z`. Responses include fields at their default value, such as `false`, `0`, an empty string, or an empty list. A field that has no value set, such as an unset object, isn't in the response.

A `PATCH` request updates only the fields you send and leaves the rest unchanged:

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/$PROJECT_ID" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"enableUserDataRecording":false}'

```

Some fields replace the whole value instead:

- The `filterParams` of a webhook. To learn more, see [Webhooks](https://docs.livekit.io/reference/api/projects/webhooks.md).
- The `pinnedRegions` of a project. An empty list of regions clears the pins.
- The `piiRedactionCategories` of a project. The API ignores an empty list, so you can't clear the categories this way.

> 🔥 **Confirm the settings you sent**
> 
> The API ignores an unknown field instead of rejecting the request, so a misspelled name such as `enableUserDataRecordng` has no effect and returns no error. Read the response to check the settings you sent.

## Pagination

List endpoints use a cursor to return results in pages. The list endpoints in this reference put their results in `items`, include a `pageInfo` object, and accept these query parameters:

- **`page.cursor`** _(string)_ (optional): A cursor from a previous response. Omit it to start from the beginning.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. If you omit it or send `0`, the API uses the default.

The default and the cap depend on what you read:

| Endpoints | Default | Maximum |
| --- | --- | --- |
| Projects, members, invites, API keys, and users | 100 | 1000 |
| Sessions, session participants, and session events | 50 | 100 |
| Session transcript, logs, traces, and metrics | 1000 | 10000 |

These lists don't use the default page sizes:

- Webhooks and webhook events return every result in one page.
- Simulation runs use a page size that the simulation service sets, and ignore `page.pageSize`.

Pass `nextCursor` back as `page.cursor` to get the next page. The `hasMore` field tells you whether another page follows. On the last page, `hasMore` is `false` and `nextCursor` is empty.

A cursor is opaque. Send a cursor only to the list that returned it, with the same filter parameters that you sent on the first request. A cursor isn't valid against a different list or a different set of filters.

**Request**

```shell
curl "https://api.livekit.cloud/v0/projects?page.pageSize=50&page.cursor=$CURSOR" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [],
  "pageInfo": { "nextCursor": "InBfMWEyYjNjNGQ1ZTZmIg", "hasMore": true }
}

```

## Rate limits

The API limits the requests to each project per minute. All requests to a project count toward the same limit, from every user, token, and CLI command. Each request counts as one, whatever the endpoint. Requests that don't name a project, such as a request for the current user, don't count. The limit depends on the plan of the project.

| Plan | Requests per minute |
| --- | --- |
| Build | 60 |
| Ship | 120 |
| Scale | 600 |
| Enterprise | 600, or higher on request |

When a project reaches its limit, the API returns status `429`. The response has no `Retry-After` header, so wait, and then send the request again.

## Errors

The API uses these status codes. The error body gives the gRPC code in its `code` field.

| HTTP status | gRPC code | Meaning |
| --- | --- | --- |
| `400` | `3` (InvalidArgument), `9` (FailedPrecondition) | The request is malformed, the resource isn't in a state that permits the operation, or you reached an account limit, such as the number of projects. |
| `401` | `16` (Unauthenticated) | The token is missing, expired, or unknown. To learn more, see [Authentication](#authentication). |
| `403` | `7` (PermissionDenied) | Your role doesn't permit the operation. To learn more, see [Roles](#roles). |
| `404` | `5` (NotFound) | The resource doesn't exist, or you can't see it. |
| `409` | `6` (AlreadyExists) | The resource already exists. For example, another project already uses the subdomain. |
| `429` | `8` (ResourceExhausted) | You sent too many requests. Wait and retry. To learn more, see [Rate limits](#rate-limits). |
| `499` | `1` (Canceled) | The client closed the connection before the API responded. It appears in logs, not in a response. |
| `500` | `13` (Internal) | An unexpected LiveKit-side failure. Retry, and report the failure with the [request ID](#request-ids). |
| `501` | `12` (Unimplemented) | The endpoint isn't available yet. |
| `503` | `14` (Unavailable) | A LiveKit service that the API uses is unavailable. Retry. |
| `504` | `4` (DeadlineExceeded) | The request timed out. Retry. |

Every error returns a JSON body with a numeric `code`, a `message`, and `details`. The `code` is a [gRPC status code](https://grpc.io/docs/guides/status-codes/), which is finer grained than the HTTP status. For example, a `400` is `3` (InvalidArgument) when the request is malformed, and `9` (FailedPrecondition) when the resource isn't in a state that permits the operation. To tell those apart, read `code`.

**404 Not Found**

```json
{
  "code": 5,
  "message": "project not found",
  "details": []
}

```

**400 Bad Request**

```json
{
  "code": 9,
  "message": "project has no API key",
  "details": []
}

```

**401 Unauthorized**

```json
{
  "code": 16,
  "message": "authentication required",
  "details": []
}

```

Most errors leave `details` empty. Some errors include typed context. For example, a session observability read returns `400` with an `ObservabilityDisabled` detail when user data recording is off for the project and no data exists. The detail links to the observability settings of the project. The `message` describes the failure for developers, so don't show it to an end user.

With a valid token, a request to a path that the API doesn't serve returns `404` with code `5` and the message `not found`. Without a valid token, it returns `401`.

### Request IDs

Every response includes an `X-Request-Id` header. Include it when you report a problem. If you set the header on a request, the API returns your value.

```text
X-Request-Id: 57b5fab65eb4f5f3cd5a847085869b0a

```

## Resources

These resources have a reference page, an `lk` command, or both. For the commands and their flags, see the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md) reference.

| Resource | Reference | CLI |
| --- | --- | --- |
| Projects | [Projects](https://docs.livekit.io/reference/api/projects.md) | `lk project` |
| Project members | [Project members](https://docs.livekit.io/reference/api/projects/members.md) | `lk project member` |
| Project invites | [Project invites](https://docs.livekit.io/reference/api/projects/invites.md) | `lk project invite` |
| API keys | [API keys](https://docs.livekit.io/reference/api/projects/keys.md) | `lk project key` |
| Webhooks | [Webhooks](https://docs.livekit.io/reference/api/projects/webhooks.md) | `lk project webhook` |
| Sessions | [Sessions](https://docs.livekit.io/reference/api/projects/sessions.md) | `lk analytics session` |
| Session transcripts, logs, traces, and metrics | [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md) | `lk analytics session` |
| Logs | [Logs](https://docs.livekit.io/reference/api/projects/logs.md) |  |
| Agent insights | [Agent insights](https://docs.livekit.io/reference/api/projects/agent-insights.md) |  |
| Agent Simulations | [Agent Simulations](https://docs.livekit.io/reference/api/projects/simulations.md) | `lk agent simulate` |
| Inbound trunks | [Inbound trunks](https://docs.livekit.io/reference/api/projects/inbound-trunks.md) | `lk sip inbound` |
| Outbound trunks | [Outbound trunks](https://docs.livekit.io/reference/api/projects/outbound-trunks.md) | `lk sip outbound` |
| Dispatch rules | [Dispatch rules](https://docs.livekit.io/reference/api/projects/dispatch-rules.md) | `lk sip dispatch` |
| SIP participants | [SIP participants](https://docs.livekit.io/reference/api/projects/sip-participants.md) | `lk sip participant` |
| SIP call PCAPs | [SIP calls](https://docs.livekit.io/reference/api/projects/sip-calls.md) | `lk sip call` |
| Phone numbers | [Phone numbers](https://docs.livekit.io/reference/api/projects/phone-numbers.md) | `lk number` |
| Agents | [Agents](https://docs.livekit.io/reference/api/projects/agents.md) | `lk agent` |
| Agent secrets | [Agent secrets](https://docs.livekit.io/reference/api/projects/agents/secrets.md) | `lk agent secrets` |
| Agent versions | [Agent versions](https://docs.livekit.io/reference/api/projects/agents/versions.md) | `lk agent versions` |
| Agent embed widget | [Agent embed widget](https://docs.livekit.io/reference/api/projects/agents/embed.md) |  |
| Agent Builder | [Agent Builder](https://docs.livekit.io/reference/api/projects/agent-builder.md) |  |
| Agent client settings | [Agent client settings](https://docs.livekit.io/reference/api/projects/agent-client-settings.md) |  |
| Private Links | [Private Links](https://docs.livekit.io/reference/api/projects/private-links.md) | `lk agent private-link` |
| Users | [Users](https://docs.livekit.io/reference/api/users.md) | `lk user` |
