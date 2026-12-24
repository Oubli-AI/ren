
## API keys

## Overview

The API key endpoints manage the credentials for a project. An API key and its secret let your own server sign [access tokens](https://docs.livekit.io/frontends/reference/tokens-grants.md), which clients use to join rooms. You can also skip the secret and have LiveKit [create a token](#create-token) for you.

A project has the following kinds of key. They grant the same full access to the project, and differ only in who owns them:

- A personal key belongs to the member who generated it. When you [generate a key](#generate-key), you get a personal key by default.
- A service account key has no owner. Set `isServiceAccount` to `true` when you generate it.
- An agent key belongs to a cloud agent. LiveKit creates these for you, and [listing keys](#list-keys) leaves them out unless you set `includeAgentKeys`.

Key ownership determines what happens when someone loses access. Removing a member revokes the personal keys they own, but service account and agent keys remain valid. Use a service account key for a production server, CI, or anything else that must keep running after a person leaves. To learn more, see [Project members](https://docs.livekit.io/reference/api/projects/members.md#member-removal).

When you [generate a key](#generate-key), the response includes the secret only once. Store it right away. To replace a lost secret, delete the key and generate another. To [list the keys](#list-keys) of one member, set `ownerId` to their user ID.

When you [create a token](#create-token), LiveKit signs it with the oldest key of the project that isn't an agent key. If the project has no such key, the request returns `400`. A token lasts 10 minutes by default, and 24 hours at most.

Listing, generating, and deleting keys need the Admin role on the project.

To create a token, your role must permit every grant in the request. When the grants need different roles, you need the highest one:

| Grants | Required role |
| --- | --- |
| `video.roomList` | Read |
| Room, room management, recording, ingress, agent dispatch, agent endpoint, SIP, simulation, inference, and observability | Write |
| `agent.admin` | Admin |

To call these endpoints from the CLI, use the `lk project key` commands, for example `lk project key list`. The `lk token create` command [creates a token](#create-token) the same way.

## The access key object

The metadata of a project API key. A list never includes the secret. Only `GenerateKey` returns it.

- **`apiKey`** _(string)_: The API key ID (`API...`). The secret is returned only when the key is generated.

- **`createdAt`** _(timestamp)_: When the key was generated.

- **`updatedAt`** _(timestamp)_: When the key was last changed.

- **`description`** _(string)_: A label for the key.

- **`ownerId`** _(string)_: The user who owns the key. Empty for a key with no owner, such as a service account key.

- **`ownerEmail`** _(string)_: The email address of the owner. Empty for a key with no owner.

- **`agentId`** _(string)_: The cloud agent that the key belongs to. Set only for agent keys.

**The access key object**

```json
{
  "apiKey": string,
  "createdAt": timestamp,
  "updatedAt": timestamp,
  "description": string,
  "ownerId": string,
  "ownerEmail": string,
  "agentId": string
}

```

## List keys

`GET /v0/projects/{projectId}/keys`

Lists the API keys of a project, oldest first. The list does not include the secrets.

Returns a list of [AccessKey](#the-access-key-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`includeAgentKeys`** _(boolean)_ (optional): When `true`, the list includes the keys of cloud agents. By default, the list does not include them.

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`ownerId`** _(string)_ (optional): The ID of a user. Returns only the keys that this user owns. When empty, returns the keys of every owner and the keys with no owner.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/keys" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "apiKey": "APIeU7rRlbo7Xp1",
      "createdAt": "2025-11-04T15:02:11Z",
      "updatedAt": "2025-11-04T15:02:11Z",
      "description": "Server-side token minting",
      "ownerId": "",
      "ownerEmail": "",
      "agentId": ""
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Generate key

`POST /v0/projects/{projectId}/keys`

Creates an API key and secret for the project. The response includes the secret. You cannot read the secret again.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`description`** _(string)_ (optional): A label for the key.

- **`isServiceAccount`** _(boolean)_ (optional): When `true`, the key has no owner, and it belongs to the project. `ListKeys` with an `ownerId` does not return it, and it stays when the user who created it leaves the project.

**Response fields**

- **`apiKey`** _(string)_: The `apiKey` value.

- **`secret`** _(string)_: The `secret` value.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/keys" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Server-side token minting",
    "isServiceAccount": true
  }'

```

**Response**

```json
{
  "apiKey": "APIeU7rRlbo7Xp1",
  "secret": "Xk7pQ2mRvN9wLz4tYb8sHc3jFd6gKe1aUq5oWi0rEn"
}

```

## Delete key

`DELETE /v0/projects/{projectId}/keys/{apiKey}`

Deletes an API key and its secret from a project. You cannot undo the delete. A key that does not exist, or that belongs to another project, returns `NotFound`, so a retry returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`apiKey`** _(string)_: The API key ID (`API...`).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/keys/${API_KEY}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Create token

`POST /v0/projects/{projectId}/tokens`

Creates a short-lived LiveKit access token for the project. The API signs the token, so a signed-in user can call the LiveKit server APIs, such as rooms, SIP, and egress, or join a room without an API secret.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`grants`** _(TokenGrants)_ (optional): The grants of the token. Your project role must cover every grant that you request.

To learn more, see [TokenGrants](#token-grants).

- **`ttlSeconds`** _(integer)_ (optional): The token lifetime, in seconds. `0` means the default, 10 minutes. The maximum is 86400 (24 hours). A larger value returns `InvalidArgument`.

**Response fields**

- **`token`** _(string)_: The signed JWT. Depending on the grants, send it as `Authorization: Bearer` to the server APIs of the project, or use it to join a room.

- **`expiresAt`** _(timestamp)_: The `expiresAt` value.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/tokens" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "grants": {
      "identity": "caller-4821",
      "name": "Alex Rivera",
      "video": {
        "room": "support-4821",
        "roomJoin": true,
        "canPublish": true,
        "canSubscribe": true
      }
    },
    "ttlSeconds": 3600
  }'

```

**Response**

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJuYW1lIjoiQWxleCBSaXZlcmEiLCJ2aWRlbyI6eyJyb29tIjoic3VwcG9ydC00ODIxIiwicm9vbUpvaW4iOnRydWUsImNhblB1Ymxpc2giOnRydWUsImNhblN1YnNjcmliZSI6dHJ1ZX0sImlzcyI6IkFQSWVVN3JSbGJvN1hwMSIsImV4cCI6MTc2ODQ0NDIxNSwibmJmIjoxNzY4NDQwNjE1LCJzdWIiOiJjYWxsZXItNDgyMSJ9._NP884k2BSh6VMYuOSOVjchU87rVN1TP8zHP1pUQ7PU",
  "expiresAt": "2026-01-15T02:30:15Z"
}

```

## Types

Types used by these endpoints, alongside [the access key object](#the-access-key-object).

### AgentDatabase

The permissions of a database token for standalone agent databases (`DB_...`). `read`, `write` and `delete` apply to the databases in `databaseIds`; `create` and `list` apply to the project. A thread's own database is reached through the thread's grant.

- **`databaseIds`** _(Array<string>)_ (optional): The databases the read, write and delete permissions apply to (`DB_...`).

- **`read`** _(boolean)_ (optional): Read the databases in `databaseIds`.

- **`write`** _(boolean)_ (optional): Write the databases in `databaseIds`.

- **`create`** _(boolean)_ (optional): Create databases in the project.

- **`list`** _(boolean)_ (optional): List the project's databases.

- **`delete`** _(boolean)_ (optional): Delete the databases in `databaseIds`.

### AgentEndpoint

The permission to call the non-public HTTP endpoints of an agent.

- **`call`** _(boolean)_ (optional): Call the endpoints.

- **`agentName`** _(string)_ (optional): The name of one agent. When empty, the grant applies to every agent of the project.

- **`deployment`** _(string)_ (optional): One deployment of the agent. When empty, the grant applies to every deployment.

### AgentThread

The permissions of a thread token. The token can list and create threads in `scope`. It can read, write, and delete the threads in `threadIds`, for example for a frontend that shows one conversation. When `all` is `true`, the token can act on every thread of the project. The action flags still apply. With `sql`, the token can open the database of each thread that it covers.

- **`scope`** _(string)_ (optional): The scope the list and create permissions apply to.

- **`threadIds`** _(Array<string>)_ (optional): The threads the read, write, and delete permissions apply to.

- **`list`** _(boolean)_ (optional): List the threads in `scope`.

- **`create`** _(boolean)_ (optional): Create a thread in `scope`.

- **`write`** _(boolean)_ (optional): Write the threads in `threadIds`.

- **`read`** _(boolean)_ (optional): Read the threads in `threadIds`.

- **`delete`** _(boolean)_ (optional): Delete the threads in `threadIds`.

- **`all`** _(boolean)_ (optional): Extend the read, write, and delete permissions to every thread of the project.

- **`sql`** _(boolean)_ (optional): Open the database of each thread that the read, write, and delete permissions apply to. The ID of the database of a thread is the thread ID (`AT_...`).

### Inference

- **`perform`** _(boolean)_ (optional): Every inference feature: LLM, STT, and TTS.

### Observability

- **`write`** _(boolean)_ (optional): Publish observability data, including the telemetry of a client SDK.

- **`clientWrite`** _(boolean)_ (optional): Publish only the telemetry of a client SDK. `write` includes this access.

### Sip

The permissions for the SIP server API.

- **`admin`** _(boolean)_ (optional): Every SIP feature.

- **`call`** _(boolean)_ (optional): Make outbound SIP calls.

### TokenGrants

The claims of a LiveKit access token. The field names match the JSON claims of the token, so the claims JSON of a token is a valid `TokenGrants`.

- **`identity`** _(string)_ (optional): The identity of the participant: the subject of the token.

- **`name`** _(string)_ (optional): The display name of the participant.

- **`kind`** _(string)_ (optional): The kind of participant: `standard`, `ingress`, `egress`, `sip`, or `agent`.

- **`kindDetails`** _(Array<string>)_ (optional): The `kindDetails` value.

- **`video`** _(Video)_ (optional): Room and participant permissions.

To learn more, see [Video](#video).

- **`sip`** _(Sip)_ (optional): SIP server API permissions.

To learn more, see [Sip](#sip).

- **`agent`** _(TokenGrants.Agent)_ (optional): Agent server API permissions.

To learn more, see [TokenGrants.Agent](#token-grants-agent).

- **`inference`** _(Inference)_ (optional): Inference permissions.

To learn more, see [Inference](#inference).

- **`observability`** _(Observability)_ (optional): Observability permissions.

To learn more, see [Observability](#observability).

- **`roomConfig`** _(RoomConfiguration)_ (optional): The configuration of a room that this participant creates when it joins, with its agent dispatches.

To learn more, see [RoomConfiguration](https://docs.livekit.io/reference/other/roomservice-api.md#roomconfiguration).

- **`roomPreset`** _(string)_ (optional): The name of a LiveKit Cloud room configuration preset. The fields in `roomConfig` override it.

- **`metadata`** _(string)_ (optional): Metadata carried on the participant.

- **`attributes`** _(Map<string, string>)_ (optional): Attributes carried on the participant.

- **`agentEndpoint`** _(AgentEndpoint)_ (optional): Permission to call an agent's non-public HTTP endpoints.

To learn more, see [AgentEndpoint](#agent-endpoint).

- **`agentThread`** _(AgentThread)_ (optional): Agent thread permissions.

To learn more, see [AgentThread](#agent-thread).

- **`agentDatabase`** _(AgentDatabase)_ (optional): Agent database permissions.

To learn more, see [AgentDatabase](#agent-database).

### TokenGrants.Agent

The permissions for the agent server API.

- **`admin`** _(boolean)_ (optional): Create, update, and delete cloud agents.

- **`simulationAdmin`** _(boolean)_ (optional): Manage the simulations and scenarios that evaluate an agent.

- **`dispatchAdmin`** _(boolean)_ (optional): Manage the agent dispatch queue of the project.

### Video

The room and participant permissions.

- **`roomCreate`** _(boolean)_ (optional): When `true`, the token can create rooms with the server API.

- **`roomList`** _(boolean)_ (optional): When `true`, the token can list rooms with the server API.

- **`roomRecord`** _(boolean)_ (optional): When `true`, the token can start and manage egress with the server API.

- **`roomAdmin`** _(boolean)_ (optional): When `true`, the token can manage `room` with the server API. When `room` is empty, the token can manage every room.

- **`roomJoin`** _(boolean)_ (optional): When `true`, the participant can join `room`.

- **`room`** _(string)_ (optional): The room the join and admin permissions apply to. Required when either is set.

- **`canPublish`** _(boolean)_ (optional): When `true`, the participant can publish tracks. Unset means `true`.

- **`canSubscribe`** _(boolean)_ (optional): Subscribe to tracks. Unset means allowed.

- **`canPublishData`** _(boolean)_ (optional): Publish data to the room. Unset means allowed.

- **`canPublishSources`** _(Array<string>)_ (optional): The sources that the participant can publish, such as `camera` and `microphone`.

- **`canUpdateOwnMetadata`** _(boolean)_ (optional): Update the participant's own metadata. Unset means allowed.

- **`ingressAdmin`** _(boolean)_ (optional): When `true`, the token can manage ingress with the server API.

- **`hidden`** _(boolean)_ (optional): Hide the participant from the others in the room.

- **`recorder`** _(boolean)_ (optional): Tell the room the participant is a recorder.

- **`agent`** _(boolean)_ (optional): Register as an Agents framework worker.

- **`canSubscribeMetrics`** _(boolean)_ (optional): Subscribe to metrics.

- **`canManageAgentSession`** _(boolean)_ (optional): Manage an agent session through RemoteSession.

- **`destinationRoom`** _(string)_ (optional): The room to move or forward participants to.
