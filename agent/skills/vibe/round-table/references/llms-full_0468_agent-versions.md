
## Agent versions

## Overview

Each deploy of an agent builds a version. For how builds work, see [Builds and Dockerfiles](https://docs.livekit.io/deploy/agents/builds.md).

To follow a build, poll [List agent versions](#list-agent-versions) until the version has the status `Available` or `Failed`. Some builds end without a version, so also stop when [Get agent](https://docs.livekit.io/reference/api/projects/agents.md#get-agent) shows that the deployment no longer has the status Building, or after a timeout, such as 15 minutes. The [build log](#get-agent-build-log) exists after the build ends. To run an earlier version on production, [roll back](https://docs.livekit.io/reference/api/projects/agents.md#rollback-agent) the agent.

These endpoints need the Read role on the project.

To list versions from the CLI, use the `lk agent versions` command.

## List agent versions

`GET /v0/projects/{projectId}/agents/{agentId}/versions`

Lists the versions of an agent that runs on LiveKit Cloud, newest first. Each deploy makes a version. The list is always one page. An agent that is not in the project returns `NotFound`.

Returns a list of [livekit.AgentVersion](#livekit-agent-version) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/versions" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "version": "rT4mVq8KxN2p",
      "current": true,
      "createdAt": "2026-01-14T18:20:05Z",
      "deployedAt": "2026-01-14T18:20:05Z",
      "attributes": {
        "git_branch": "main",
        "git_commit": "1a2b3c4"
      },
      "status": "Available",
      "owner": "",
      "draining": false,
      "active": true
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Get agent build log

`GET /v0/projects/{projectId}/agents/{agentId}/versions/{version}/build-log`

Returns the build log of a version of an agent that runs on LiveKit Cloud. The log exists after the build ends. A version that is still building, or that has no build log, returns `NotFound`. An agent that is not in the project returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

- **`version`** _(string)_: The version of the agent, as `ListAgentVersions` returns it. To read the log of the last build, use the `version` of the first item that `ListAgentVersions` returns.

**Response fields**

- **`text`** _(string)_: The build log, as plain text. The API replaces each run of bytes that are not valid UTF-8 with `U+FFFD`. When `truncated` is `true`, this is the end of the log, from the start of a line, or from the start of a character when that end has no line break.

- **`truncated`** _(boolean)_: True when the log is longer than 1 MiB after the API replaces its invalid bytes. Then `text` holds at most its last 1 MiB, where a failed build tells why it failed.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/versions/${VERSION}/build-log" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "text": "#1 Starting build\n#1 DONE 0.0s\n\n#2 [internal] load remote build context\n#2 DONE 0.1s\n",
  "truncated": false
}

```

## Types

Types used by these endpoints.

### livekit.AgentVersion

- **`version`** _(string)_: The `version` value.

- **`current`** _(boolean)_: The `current` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

- **`deployedAt`** _(timestamp)_: The `deployedAt` value.

- **`attributes`** _(Map<string, string>)_: The `attributes` value.

- **`status`** _(string)_: The `status` value.

- **`owner`** _(string)_: The `owner` value.

- **`draining`** _(boolean)_: The `draining` value.

- **`active`** _(boolean)_: The `active` value.
