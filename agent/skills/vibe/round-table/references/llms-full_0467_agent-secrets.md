
## Agent secrets

## Overview

Secrets are the environment variables and files that LiveKit Cloud gives to an agent at runtime, such as API keys. For how secrets work, see [Secrets management](https://docs.livekit.io/deploy/agents/secrets.md).

The API never returns a secret value. In a request, send each value in base64, because the value is bytes. Updating secrets restarts the agent.

These endpoints need the Admin role on the project.

To manage secrets from the CLI, use the `lk agent secrets` and `lk agent update-secrets` commands.

## List agent secrets

`GET /v0/projects/{projectId}/agents/{agentId}/secrets`

Lists the secrets of an agent that runs on LiveKit Cloud, in name order. Returns the names, kinds and times of the secrets, never their values. The list is always one page. An agent that is not in the project returns `NotFound`.

Returns a list of [AgentSecret](https://docs.livekit.io/reference/api/projects/agents.md#agent-secret) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/secrets" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "name": "OPENAI_API_KEY",
      "value": "",
      "createdAt": "2026-01-10T16:02:11Z",
      "updatedAt": "2026-01-12T09:45:30Z",
      "kind": "AGENT_SECRET_KIND_ENVIRONMENT",
      "deployments": []
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Update agent secrets

`PATCH /v0/projects/{projectId}/agents/{agentId}/secrets`

Sets and removes secrets of an agent that runs on LiveKit Cloud. The secrets that the request does not name keep their values, unless `overwrite` is `true`. Updating secrets restarts the agent, as `RestartAgent` does. The API never returns a secret value. A request that is not valid fails with `InvalidArgument` and a `google.rpc.BadRequest` detail, with a field violation for each problem, such as `set[0].name`. An Agent Builder agent returns `FailedPrecondition`: update its secrets with `AgentBuilderService.UpdateAgentSecrets`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Request body**

- **`set`** _(Array<AgentSecretValue>)_ (optional): The secrets to set. A secret with the name of a secret that the agent has replaces its value.

To learn more, see [AgentSecretValue](https://docs.livekit.io/reference/api/projects/agents.md#agent-secret-value).

- **`remove`** _(Array<string>)_ (optional): The names of the secrets to remove. A name that the agent does not have is ignored. `set` and `remove` cannot both be empty, and cannot name the same secret.

- **`overwrite`** _(boolean)_ (optional): When `true`, the update replaces the secrets of the agent: it removes each secret that `set` does not name. `remove` must be empty, and `set` must hold at least one secret that LiveKit Cloud keeps. LiveKit Cloud ignores a secret with the name of a variable that it sets on each agent itself, such as `LIVEKIT_URL`, `LIVEKIT_API_KEY`, or `LIVEKIT_API_SECRET`. A request that fails can remove some of the secrets and keep the others. To finish the update, send the request again.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/secrets" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "set": [
      {
        "name": "OPENAI_API_KEY",
        "value": "c2stZXhhbXBsZQ=="
      }
    ],
    "remove": [
      "LEGACY_API_KEY"
    ]
  }'

```

**Response**

```json
{}

```
