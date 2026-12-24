
## Private Links

## Overview

A Private Link connects your deployed agents to a service in your AWS or Azure network without exposing the service to the public internet. For how Private Links work, see [Private Links](https://docs.livekit.io/deploy/agents/private-links.md).

Agents reach the service at the `connectionEndpoint` value of the link. Use it after the link status is `PRIVATE_LINK_STATUS_HEALTHY`.

Every endpoint here needs the Write role on the project, including the reads.

To manage Private Links from the CLI, use the `lk agent private-link` commands, for example `lk agent private-link list`.

## List private links

`GET /v0/projects/{projectId}/private-links`

Lists the private links of the project, in name order, with the health of each one. The list is always one page.

Returns a list of [PrivateLink](#private-link) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/private-links" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "link": {
        "privateLinkId": "CAPL_Tq8wNe3HzY6c",
        "name": "customer-redis",
        "region": "us-east",
        "port": 6379,
        "endpoint": "com.amazonaws.vpce.us-east-1.vpce-svc-0a1b2c3d4e5f67890",
        "connectionEndpoint": "customer-redis-p123.link",
        "cloudRegion": "us-east-1"
      },
      "status": {
        "status": "PRIVATE_LINK_STATUS_UNKNOWN",
        "updatedAt": "2026-01-15T01:12:40Z",
        "reason": ""
      }
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create private link

`POST /v0/projects/{projectId}/private-links`

Creates a private link from the agents of the project in a LiveKit Cloud region to a service in your AWS or Azure network. Agents reach the service at the `connectionEndpoint` of the link. A project that has the maximum number of private links in the region, or a cloud region where private links are not available, returns `FailedPrecondition`.

Returns the [PrivateLink](#private-link) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`name`** _(string)_ (optional): The name of the private link: 1 to 63 lowercase letters, digits, and `-`. It starts with a letter and ends with a letter or a digit.

- **`region`** _(string)_ (optional): The LiveKit Cloud region of the agents that use the link, such as `us-east`. `GetAgentClientSettings` lists the regions in `available_regions`.

- **`port`** _(integer)_ (optional): The TCP port of the service, from 1 to 65535.

- **`endpoint`** _(string)_ (optional): The service to connect to: the name of an AWS endpoint service, or the alias or the resource ID of an Azure Private Link service.

- **`cloudRegion`** _(string)_ (optional): The cloud region of the service, such as `eastus`. Required when `endpoint` is an Azure resource ID. When empty, LiveKit reads the region from `endpoint`.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/private-links" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "customer-redis",
    "region": "us-east",
    "port": 6379,
    "endpoint": "com.amazonaws.vpce.us-east-1.vpce-svc-0a1b2c3d4e5f67890"
  }'

```

**Response**

```json
{
  "privateLink": {
    "link": {
      "privateLinkId": "CAPL_Tq8wNe3HzY6c",
      "name": "customer-redis",
      "region": "us-east",
      "port": 6379,
      "endpoint": "com.amazonaws.vpce.us-east-1.vpce-svc-0a1b2c3d4e5f67890",
      "connectionEndpoint": "customer-redis-p123.link",
      "cloudRegion": "us-east-1"
    },
    "status": {
      "status": "PRIVATE_LINK_STATUS_UNKNOWN",
      "updatedAt": "2026-01-15T01:12:40Z",
      "reason": ""
    }
  }
}

```

## Delete private link

`DELETE /v0/projects/{projectId}/private-links/{privateLinkId}`

Deletes a private link of the project. Agents can no longer reach the service through it. A private link that is not in the project returns `NotFound`. Deleting a private link a second time succeeds.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`privateLinkId`** _(string)_: The ID of the private link.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/private-links/${PRIVATE_LINK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Get private link status

`GET /v0/projects/{projectId}/private-links/{privateLinkId}/status`

Returns the health of a private link of the project. A private link that is not in the project returns `NotFound`.

Returns the [PrivateLinkStatus](https://docs.livekit.io/reference/agents/private-links-api.md#privatelinkstatus) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`privateLinkId`** _(string)_: The ID of the private link.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/private-links/${PRIVATE_LINK_ID}/status" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "status": {
    "status": "PRIVATE_LINK_STATUS_UNKNOWN",
    "updatedAt": "2026-01-15T01:12:40Z",
    "reason": ""
  }
}

```

## Types

Types used by these endpoints.

### PrivateLink

A private link of a project, with its health.

- **`link`** _(PrivateLink)_: The private link. Agents reach the service at `connectionEndpoint`.

To learn more, see [PrivateLink](https://docs.livekit.io/reference/agents/private-links-api.md#privatelink).

- **`status`** _(PrivateLinkStatus)_: The health of the private link. Unset when LiveKit could not read it. Call `GetPrivateLinkStatus` to read it again.

To learn more, see [PrivateLinkStatus](https://docs.livekit.io/reference/agents/private-links-api.md#privatelinkstatus).
