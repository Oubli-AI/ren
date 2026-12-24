
## Outbound trunks

## Overview

An outbound trunk places calls through a SIP provider. To place a call through a trunk, [create a SIP participant](https://docs.livekit.io/reference/api/projects/sip-participants.md#create-sip-participant). For how outbound trunks work, see [Outbound trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md).

A trunk password is write-only. When a password is set, responses return the string `********` (eight asterisks) in its place. When no password is set, they return an empty string. To keep the password when you replace a trunk, send `********` back as the password.

Listing and getting trunks need the Read role on the project. Creating, updating, and deleting them need the Write role.

To call these endpoints from the CLI, use the `lk sip outbound` commands, for example `lk sip outbound list`.

## List outbound trunks

`GET /v0/projects/{projectId}/sip/outbound-trunks`

Lists the outbound trunks of the project, in ID order. The list is always one page.

Returns a list of [SIPOutboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`numbers`** _(Array<string>)_ (optional): Phone numbers in E.164 format. Returns only the trunks that call from one of these numbers.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "sipTrunkId": "ST_Lb6sQv2JhYfE",
      "name": "Support outbound",
      "metadata": "",
      "address": "sip.example.com",
      "destinationCountry": "US",
      "transport": "SIP_TRANSPORT_AUTO",
      "numbers": [
        "+14155550188"
      ],
      "authUsername": "acme-outbound",
      "authPassword": "********",
      "headers": {},
      "headersToAttributes": {},
      "attributesToHeaders": {},
      "includeHeaders": "SIP_NO_HEADERS",
      "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
      "fromHost": "",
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

## Create outbound trunk

`POST /v0/projects/{projectId}/sip/outbound-trunks`

Creates an outbound trunk, which `CreateSIPParticipant` places calls through.

Returns the [SIPOutboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`trunk`** _(SIPOutboundTrunkInfo)_ (optional): The trunk to create. The API makes its ID, and ignores `sipTrunkId`.

To learn more, see [SIPOutboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "trunk": {
      "name": "Support outbound",
      "address": "sip.example.com",
      "numbers": [
        "+14155550188"
      ],
      "authUsername": "acme-outbound",
      "authPassword": "Rk3wN7pYc2Hs"
    }
  }'

```

**Response**

```json
{
  "trunk": {
    "sipTrunkId": "ST_Lb6sQv2JhYfE",
    "name": "Support outbound",
    "metadata": "",
    "address": "sip.example.com",
    "destinationCountry": "US",
    "transport": "SIP_TRANSPORT_AUTO",
    "numbers": [
      "+14155550188"
    ],
    "authUsername": "acme-outbound",
    "authPassword": "********",
    "headers": {},
    "headersToAttributes": {},
    "attributesToHeaders": {},
    "includeHeaders": "SIP_NO_HEADERS",
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "fromHost": ""
  }
}

```

## Get outbound trunk

`GET /v0/projects/{projectId}/sip/outbound-trunks/{trunkId}`

Returns an outbound trunk of the project.

Returns the [SIPOutboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`trunkId`** _(string)_: The ID of the trunk (`ST_...`).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "trunk": {
    "sipTrunkId": "ST_Lb6sQv2JhYfE",
    "name": "Support outbound",
    "metadata": "",
    "address": "sip.example.com",
    "destinationCountry": "US",
    "transport": "SIP_TRANSPORT_AUTO",
    "numbers": [
      "+14155550188"
    ],
    "authUsername": "acme-outbound",
    "authPassword": "********",
    "headers": {},
    "headersToAttributes": {},
    "attributesToHeaders": {},
    "includeHeaders": "SIP_NO_HEADERS",
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "fromHost": "",
    "createdAt": "2025-11-12T10:04:31Z",
    "updatedAt": "2025-11-12T10:04:31Z"
  }
}

```

## Update outbound trunk

`PATCH /v0/projects/{projectId}/sip/outbound-trunks/{trunkId}`

Replaces an outbound trunk, or changes some of its fields.

Returns the [SIPOutboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`trunkId`** _(string)_: The ID of the trunk (`ST_...`).

**Request body**

- **`replace`** _(SIPOutboundTrunkInfo)_ (optional): The trunk that replaces the current one. Unset fields take their default, not their current value.

At most one of `replace` and `update` is set.

To learn more, see [SIPOutboundTrunkInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkinfo).

- **`update`** _(SIPOutboundTrunkUpdate)_ (optional): The fields to change. Unset fields keep their current value.

At most one of `replace` and `update` is set.

To learn more, see [SIPOutboundTrunkUpdate](https://docs.livekit.io/reference/telephony/sip-api.md#sipoutboundtrunkupdate).

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "update": {
      "address": "sip2.example.com"
    }
  }'

```

**Response**

```json
{
  "trunk": {
    "sipTrunkId": "ST_Lb6sQv2JhYfE",
    "name": "Support outbound",
    "metadata": "",
    "address": "sip2.example.com",
    "destinationCountry": "US",
    "transport": "SIP_TRANSPORT_AUTO",
    "numbers": [
      "+14155550188"
    ],
    "authUsername": "acme-outbound",
    "authPassword": "********",
    "headers": {},
    "headersToAttributes": {},
    "attributesToHeaders": {},
    "includeHeaders": "SIP_NO_HEADERS",
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "media": {
      "onlyListedCodecs": false,
      "codecs": [],
      "dropAudioDuringDtmf": false
    },
    "fromHost": "",
    "createdAt": "2025-11-12T10:04:31Z",
    "updatedAt": "2025-11-12T10:04:31Z"
  }
}

```

## Delete outbound trunk

`DELETE /v0/projects/{projectId}/sip/outbound-trunks/{trunkId}`

Deletes an outbound trunk.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`trunkId`** _(string)_: The ID of the trunk (`ST_...`).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/outbound-trunks/${TRUNK_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```
