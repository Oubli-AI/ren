
## Inbound trunks

## Overview

An inbound trunk accepts calls from a SIP provider for a project. For how inbound trunks work, see [Inbound trunk](https://docs.livekit.io/telephony/accepting-calls/inbound-trunk.md). Phone numbers that you buy from LiveKit don't need a trunk. To send their calls to a room, add them to a [dispatch rule](https://docs.livekit.io/reference/api/projects/dispatch-rules.md).

A trunk password is write-only. When a password is set, responses return the string `********` (eight asterisks) in its place. When no password is set, they return an empty string. To keep the password when you replace a trunk, send `********` back as the password.

Listing and getting trunks need the Read role on the project. Creating, updating, and deleting them need the Write role.

To call these endpoints from the CLI, use the `lk sip inbound` commands, for example `lk sip inbound list`.

## List inbound trunks

`GET /v0/projects/{projectId}/sip/inbound-trunks`

Lists the inbound trunks of the project, in ID order. The list is always one page.

Returns a list of [SIPInboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`numbers`** _(Array<string>)_ (optional): Phone numbers in E.164 format. Returns only the trunks that accept a call to one of these numbers, including the trunks that accept a call to any number.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "sipTrunkId": "ST_Wd9pXk4RmNcT",
      "name": "Support inbound",
      "metadata": "",
      "numbers": [
        "+14155550188"
      ],
      "allowedAddresses": [],
      "allowedNumbers": [],
      "authUsername": "acme-support",
      "authPassword": "********",
      "authRealm": "",
      "headers": {},
      "headersToAttributes": {
        "X-Account-Id": "accountId"
      },
      "attributesToHeaders": {},
      "includeHeaders": "SIP_NO_HEADERS",
      "ringingTimeout": "30s",
      "ringingTimeoutStatus": "SIP_STATUS_UNKNOWN",
      "maxCallDuration": "3600s",
      "krispEnabled": true,
      "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
      "createdAt": "2025-11-12T10:04:31Z",
      "updatedAt": "2025-11-12T10:04:31Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create inbound trunk

`POST /v0/projects/{projectId}/sip/inbound-trunks`

Creates an inbound trunk. A trunk that conflicts with another trunk of the project, such as one that accepts the same number from the same callers, fails with `InvalidArgument`, and the message names the other trunk.

Returns the [SIPInboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`trunk`** _(SIPInboundTrunkInfo)_ (optional): The trunk to create. The API makes its ID, and ignores `sipTrunkId`.

To learn more, see [SIPInboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "trunk": {
      "name": "Support inbound",
      "numbers": [
        "+14155550188"
      ],
      "authUsername": "acme-support",
      "authPassword": "v8Qm2xLr5TzW",
      "ringingTimeout": "30s",
      "maxCallDuration": "3600s",
      "krispEnabled": true
    }
  }'

```

**Response**

```json
{
  "trunk": {
    "sipTrunkId": "ST_Wd9pXk4RmNcT",
    "name": "Support inbound",
    "metadata": "",
    "numbers": [
      "+14155550188"
    ],
    "allowedAddresses": [],
    "allowedNumbers": [],
    "authUsername": "acme-support",
    "authPassword": "********",
    "authRealm": "",
    "headers": {},
    "headersToAttributes": {
      "X-Account-Id": "accountId"
    },
    "attributesToHeaders": {},
    "includeHeaders": "SIP_NO_HEADERS",
    "ringingTimeout": "30s",
    "ringingTimeoutStatus": "SIP_STATUS_UNKNOWN",
    "maxCallDuration": "3600s",
    "krispEnabled": true,
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE"
  }
}

```

## Get inbound trunk

`GET /v0/projects/{projectId}/sip/inbound-trunks/{trunkId}`

Returns an inbound trunk of the project.

Returns the [SIPInboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`trunkId`** _(string)_: The ID of the trunk (`ST_...`).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "trunk": {
    "sipTrunkId": "ST_Wd9pXk4RmNcT",
    "name": "Support inbound",
    "metadata": "",
    "numbers": [
      "+14155550188"
    ],
    "allowedAddresses": [],
    "allowedNumbers": [],
    "authUsername": "acme-support",
    "authPassword": "********",
    "authRealm": "",
    "headers": {},
    "headersToAttributes": {
      "X-Account-Id": "accountId"
    },
    "attributesToHeaders": {},
    "includeHeaders": "SIP_NO_HEADERS",
    "ringingTimeout": "30s",
    "ringingTimeoutStatus": "SIP_STATUS_UNKNOWN",
    "maxCallDuration": "3600s",
    "krispEnabled": true,
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "createdAt": "2025-11-12T10:04:31Z",
    "updatedAt": "2025-11-12T10:04:31Z"
  }
}

```

## Update inbound trunk

`PATCH /v0/projects/{projectId}/sip/inbound-trunks/{trunkId}`

Replaces an inbound trunk, or changes some of its fields.

Returns the [SIPInboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`trunkId`** _(string)_: The ID of the trunk (`ST_...`).

**Request body**

- **`replace`** _(SIPInboundTrunkInfo)_ (optional): The trunk that replaces the current one. Unset fields take their default, not their current value.

At most one of `replace` and `update` is set.

To learn more, see [SIPInboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkinfo).

- **`update`** _(SIPInboundTrunkUpdate)_ (optional): The fields to change. Unset fields keep their current value.

At most one of `replace` and `update` is set.

To learn more, see [SIPInboundTrunkUpdate](https://docs.livekit.io/reference/telephony/sip-api.md#sipinboundtrunkupdate).

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "update": {
      "numbers": {
        "add": [
          "+14155550199"
        ]
      }
    }
  }'

```

**Response**

```json
{
  "trunk": {
    "sipTrunkId": "ST_Wd9pXk4RmNcT",
    "name": "Support inbound",
    "metadata": "",
    "numbers": [
      "+14155550188",
      "+14155550199"
    ],
    "allowedAddresses": [],
    "allowedNumbers": [],
    "authUsername": "acme-support",
    "authPassword": "********",
    "authRealm": "",
    "headers": {},
    "headersToAttributes": {
      "X-Account-Id": "accountId"
    },
    "attributesToHeaders": {},
    "includeHeaders": "SIP_NO_HEADERS",
    "ringingTimeout": "30s",
    "ringingTimeoutStatus": "SIP_STATUS_UNKNOWN",
    "maxCallDuration": "3600s",
    "krispEnabled": true,
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "media": {
      "onlyListedCodecs": false,
      "codecs": [],
      "dropAudioDuringDtmf": false
    },
    "createdAt": "2025-11-12T10:04:31Z",
    "updatedAt": "2025-11-12T10:04:31Z"
  }
}

```

## Delete inbound trunk

`DELETE /v0/projects/{projectId}/sip/inbound-trunks/{trunkId}`

Deletes an inbound trunk.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`trunkId`** _(string)_: The ID of the trunk (`ST_...`).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/inbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```
