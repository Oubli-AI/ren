
## Webhooks

## Overview

A webhook delivers the events from a project to a URL you control. A project can subscribe to its room, participant, track, egress, and ingress events. Some projects can also subscribe to agent job events. To get the events that a project can subscribe to, [list the webhook events](#list-webhook-events). For what each event means, see [Webhooks](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md).

When you leave `signingKey` empty, LiveKit signs deliveries with the oldest key of the project that isn't an agent key, and stores that key as the webhook's signing key. Adding keys later doesn't change it. If the project has no such key, the request returns `400`.

Listing webhooks and event types needs the Read role on the project. Creating, updating, deleting, and sending a test event need the Write role.

To call these endpoints from the CLI, use the `lk project webhook` commands, for example `lk project webhook list`.

## The webhook object

A webhook destination of a project.

- **`id`** _(string)_: The webhook ID.

- **`name`** _(string)_: A label for the destination.

- **`url`** _(string)_: The URL that receives the events.

- **`signingKey`** _(string)_: The API key of this project whose secret signs each delivery. It is a key ID, not a secret. Empty signs with the oldest key in the project.

- **`filterParams`** _(FilterParams)_: The events to send, named by `includeEvents` or `excludeEvents`. Read the names from List webhook events.

To learn more, see [FilterParams](https://docs.livekit.io/reference/api/projects.md#filter-params).

**The webhook object**

```json
{
  "id": string,
  "name": string,
  "url": string,
  "signingKey": string,
  "filterParams": FilterParams
}

```

## List webhooks

`GET /v0/projects/{projectId}/webhooks`

Lists the webhook destinations for the project, in the order that they were added. The list is always one page.

Returns the full list of [Webhook](#the-webhook-object) objects.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "g6XsddOuxpVhFTCdEAqBCL",
      "name": "order-events",
      "url": "https://example.com/hooks/livekit",
      "signingKey": "APIeU7rRlbo7Xp1",
      "filterParams": {
        "includeEvents": [
          "room_started",
          "room_finished"
        ],
        "excludeEvents": []
      }
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create webhook

`POST /v0/projects/{projectId}/webhooks`

Creates a webhook destination for a project. It delivers LiveKit Cloud events only, such as room, participant, track, egress, ingress and agent job events; it doesn't receive or forward events from other services, such as SMS. A `url` that is not an absolute HTTP or HTTPS URL with a public address returns `InvalidArgument`. An event in `filterParams` that `ListWebhookEvents` does not return, or a `signingKey` that is not an API key of the project, also returns `InvalidArgument`. When `signingKey` is empty and the project has no API key, the request fails with `FailedPrecondition`. The call is not idempotent: a retry creates a second webhook.

Returns the [Webhook](#the-webhook-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`name`** _(string)_ (optional): A label for the destination.

- **`url`** _(string)_ (optional): The HTTP or HTTPS URL that receives the deliveries as POST requests.

- **`signingKey`** _(string)_ (optional): The API key of this project whose secret signs the deliveries. Optional. When empty, the API uses the oldest API key of the project and saves it on the webhook.

- **`filterParams`** _(FilterParams)_ (optional): The names of the events to deliver, from `ListWebhookEvents`. When unset, the webhook gets every event.

To learn more, see [FilterParams](https://docs.livekit.io/reference/api/projects.md#filter-params).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "order-events",
    "url": "https://example.com/hooks/livekit",
    "filterParams": {
      "includeEvents": [
        "room_started",
        "room_finished"
      ]
    }
  }'

```

**Response**

```json
{
  "webhook": {
    "id": "g6XsddOuxpVhFTCdEAqBCL",
    "name": "order-events",
    "url": "https://example.com/hooks/livekit",
    "signingKey": "APIeU7rRlbo7Xp1",
    "filterParams": {
      "includeEvents": [
        "room_started",
        "room_finished"
      ],
      "excludeEvents": []
    }
  }
}

```

## Update webhook

`PATCH /v0/projects/{projectId}/webhooks/{webhookId}`

Updates a webhook destination of a project, and returns the updated webhook. A field that you do not set keeps its value. A set `filterParams` replaces the whole filter. The checks of `CreateWebhook` apply to the new values, and a failed check returns `InvalidArgument`. A webhook that does not exist returns `NotFound`.

Returns the [Webhook](#the-webhook-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`webhookId`** _(string)_: The webhook ID.

**Request body**

The changes to a webhook. An unset field keeps its value.

- **`name`** _(string)_ (optional): A label for the destination.

- **`url`** _(string)_ (optional): The URL that receives the events.

- **`signingKey`** _(string)_ (optional): The API key of this project whose secret signs the deliveries. When unset or empty, the signing key does not change.

- **`filterParams`** _(FilterParams)_ (optional): The names of the events to deliver. A set filter replaces the whole filter. An empty filter delivers every event.

To learn more, see [FilterParams](https://docs.livekit.io/reference/api/projects.md#filter-params).

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks/${WEBHOOK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/hooks/livekit/v2"
  }'

```

**Response**

```json
{
  "webhook": {
    "id": "g6XsddOuxpVhFTCdEAqBCL",
    "name": "order-events",
    "url": "https://example.com/hooks/livekit/v2",
    "signingKey": "APIeU7rRlbo7Xp1",
    "filterParams": {
      "includeEvents": [
        "room_started",
        "room_finished"
      ],
      "excludeEvents": []
    }
  }
}

```

## Delete webhook

`DELETE /v0/projects/{projectId}/webhooks/{webhookId}`

Deletes a webhook destination from a project. The project stops sending events to its URL. A webhook that does not exist returns `NotFound`, so a retry returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`webhookId`** _(string)_: The webhook ID.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks/${WEBHOOK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Send test webhook

`POST /v0/projects/{projectId}/webhooks/{webhookId}:test`

Sends one sample event to a webhook destination, and returns the answer of the receiver. The API sends only to this webhook, ignores the webhook filter, and signs the request as it signs real deliveries. When the signing key of the webhook is not an API key of the project, the API signs with the oldest API key. The API makes one attempt and waits up to 10 seconds. A failed delivery shows in the response, not as an error. An `event` that `ListWebhookEvents` does not return gets `InvalidArgument`. A webhook that does not exist returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`webhookId`** _(string)_: The webhook ID.

**Request body**

- **`event`** _(string)_ (optional): The event to send: one of the names from `ListWebhookEvents`. The API sends it with sample data and ignores the webhook filter. Unset sends `room_started`.

**Response fields**

- **`statusCode`** _(int32)_: The HTTP status of the response from the receiver. `0` when no response arrived.

- **`error`** _(string)_: The reason that no response arrived, such as a timeout or a refused connection. Empty when `statusCode` is set.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhooks/${WEBHOOK_ID}:test" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "event": "room_started"
  }'

```

**Response**

```json
{
  "statusCode": 200,
  "error": ""
}

```

## List webhook events

`GET /v0/projects/{projectId}/webhook-events`

Lists the event names that the webhooks of a project can receive. The list is always one page.

Returns the full list of string values.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/webhook-events" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    "room_started",
    "room_finished",
    "participant_joined",
    "participant_left",
    "participant_connection_aborted",
    "track_published",
    "track_unpublished",
    "egress_started",
    "egress_updated",
    "egress_ended",
    "ingress_started",
    "ingress_ended"
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```
