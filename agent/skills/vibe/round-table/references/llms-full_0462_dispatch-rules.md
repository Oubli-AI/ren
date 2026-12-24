
## Dispatch rules

## Overview

A dispatch rule sends each inbound call to a room. For how dispatch rules work, see [Dispatch rule](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md).

Listing and getting rules need the Read role on the project. Creating, updating, and deleting them need the Write role.

To call these endpoints from the CLI, use the `lk sip dispatch` commands, for example `lk sip dispatch list`.

## List dispatch rules

`GET /v0/projects/{projectId}/sip/dispatch-rules`

Lists the dispatch rules of the project, in ID order. The list is always one page.

Returns a list of [SIPDispatchRuleInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`trunkIds`** _(Array<string>)_ (optional): Trunk IDs (`ST_...`) or phone number IDs (`PN_...`). Returns only the rules that apply to one of them, including the rules that apply to every trunk.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
      "rule": {
        "dispatchRuleIndividual": {
          "roomPrefix": "support-",
          "pin": "",
          "noRandomness": false
        }
      },
      "trunkIds": [
        "PN_PPN_7kWq2mRtXv4N"
      ],
      "hidePhoneNumber": false,
      "inboundNumbers": [],
      "numbers": [],
      "name": "Support calls",
      "metadata": "",
      "attributes": {},
      "roomPreset": "",
      "roomConfig": {
        "name": "",
        "emptyTimeout": 0,
        "departureTimeout": 0,
        "maxParticipants": 0,
        "metadata": "",
        "minPlayoutDelay": 0,
        "maxPlayoutDelay": 0,
        "syncStreams": false,
        "agents": [
          {
            "agentName": "support-agent",
            "metadata": "",
            "restartPolicy": "JRP_ON_FAILURE",
            "deployment": "",
            "attributes": {},
            "threadId": ""
          }
        ],
        "tags": {}
      },
      "media": {
        "onlyListedCodecs": false,
        "codecs": [],
        "dropAudioDuringDtmf": false
      },
      "krispEnabled": true,
      "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
      "createdAt": "2025-11-10T17:22:05Z",
      "updatedAt": "2025-11-10T17:22:05Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create dispatch rule

`POST /v0/projects/{projectId}/sip/dispatch-rules`

Creates a dispatch rule. A rule applies to the trunks and the phone numbers in its `trunkIds`, or to all of them when `trunkIds` is empty. To send the calls to a phone number to a rule, add the ID of the number (`PN_...`) to `trunkIds`. To stop, remove it. A rule that conflicts with another rule of the project fails with `InvalidArgument`, and the message names the other rule.

Returns the [SIPDispatchRuleInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`dispatchRule`** _(SIPDispatchRuleInfo)_ (optional): The dispatch rule to create. The API makes its ID, and ignores `sipDispatchRuleId`.

To learn more, see [SIPDispatchRuleInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "dispatchRule": {
      "name": "Support calls",
      "trunkIds": [
        "PN_PPN_7kWq2mRtXv4N"
      ],
      "rule": {
        "dispatchRuleIndividual": {
          "roomPrefix": "support-"
        }
      },
      "roomConfig": {
        "agents": [
          {
            "agentName": "support-agent"
          }
        ]
      }
    }
  }'

```

**Response**

```json
{
  "dispatchRule": {
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
    "rule": {
      "dispatchRuleIndividual": {
        "roomPrefix": "support-",
        "pin": "",
        "noRandomness": false
      }
    },
    "trunkIds": [
      "PN_PPN_7kWq2mRtXv4N"
    ],
    "hidePhoneNumber": false,
    "inboundNumbers": [],
    "numbers": [],
    "name": "Support calls",
    "metadata": "",
    "attributes": {},
    "roomPreset": "",
    "roomConfig": {
      "name": "",
      "emptyTimeout": 0,
      "departureTimeout": 0,
      "maxParticipants": 0,
      "metadata": "",
      "minPlayoutDelay": 0,
      "maxPlayoutDelay": 0,
      "syncStreams": false,
      "agents": [
        {
          "agentName": "support-agent",
          "metadata": "",
          "restartPolicy": "JRP_ON_FAILURE",
          "deployment": "",
          "attributes": {},
          "threadId": ""
        }
      ],
      "tags": {}
    },
    "media": {
      "onlyListedCodecs": false,
      "codecs": [],
      "dropAudioDuringDtmf": false
    },
    "krispEnabled": true,
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE"
  }
}

```

## Get dispatch rule

`GET /v0/projects/{projectId}/sip/dispatch-rules/{dispatchRuleId}`

Returns a dispatch rule of the project.

Returns the [SIPDispatchRuleInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`dispatchRuleId`** _(string)_: The ID of the dispatch rule (`SDR_...`).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules/${DISPATCH_RULE_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "dispatchRule": {
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
    "rule": {
      "dispatchRuleIndividual": {
        "roomPrefix": "support-",
        "pin": "",
        "noRandomness": false
      }
    },
    "trunkIds": [
      "PN_PPN_7kWq2mRtXv4N"
    ],
    "hidePhoneNumber": false,
    "inboundNumbers": [],
    "numbers": [],
    "name": "Support calls",
    "metadata": "",
    "attributes": {},
    "roomPreset": "",
    "roomConfig": {
      "name": "",
      "emptyTimeout": 0,
      "departureTimeout": 0,
      "maxParticipants": 0,
      "metadata": "",
      "minPlayoutDelay": 0,
      "maxPlayoutDelay": 0,
      "syncStreams": false,
      "agents": [
        {
          "agentName": "support-agent",
          "metadata": "",
          "restartPolicy": "JRP_ON_FAILURE",
          "deployment": "",
          "attributes": {},
          "threadId": ""
        }
      ],
      "tags": {}
    },
    "media": {
      "onlyListedCodecs": false,
      "codecs": [],
      "dropAudioDuringDtmf": false
    },
    "krispEnabled": true,
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "createdAt": "2025-11-10T17:22:05Z",
    "updatedAt": "2025-11-10T17:22:05Z"
  }
}

```

## Update dispatch rule

`PATCH /v0/projects/{projectId}/sip/dispatch-rules/{dispatchRuleId}`

Replaces a dispatch rule, or changes some of its fields.

Returns the [SIPDispatchRuleInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`dispatchRuleId`** _(string)_: The ID of the dispatch rule (`SDR_...`).

**Request body**

- **`replace`** _(SIPDispatchRuleInfo)_ (optional): The rule that replaces the current one. Unset fields take their default, not their current value.

At most one of `replace` and `update` is set.

To learn more, see [SIPDispatchRuleInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleinfo).

- **`update`** _(SIPDispatchRuleUpdate)_ (optional): The fields to change. Unset fields keep their current value.

At most one of `replace` and `update` is set.

To learn more, see [SIPDispatchRuleUpdate](https://docs.livekit.io/reference/telephony/sip-api.md#sipdispatchruleupdate).

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules/${DISPATCH_RULE_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "update": {
      "trunkIds": {
        "add": [
          "ST_Wd9pXk4RmNcT"
        ]
      }
    }
  }'

```

**Response**

```json
{
  "dispatchRule": {
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
    "rule": {
      "dispatchRuleIndividual": {
        "roomPrefix": "support-",
        "pin": "",
        "noRandomness": false
      }
    },
    "trunkIds": [
      "PN_PPN_7kWq2mRtXv4N",
      "ST_Wd9pXk4RmNcT"
    ],
    "hidePhoneNumber": false,
    "inboundNumbers": [],
    "numbers": [],
    "name": "Support calls",
    "metadata": "",
    "attributes": {},
    "roomPreset": "",
    "roomConfig": {
      "name": "",
      "emptyTimeout": 0,
      "departureTimeout": 0,
      "maxParticipants": 0,
      "metadata": "",
      "minPlayoutDelay": 0,
      "maxPlayoutDelay": 0,
      "syncStreams": false,
      "agents": [
        {
          "agentName": "support-agent",
          "metadata": "",
          "restartPolicy": "JRP_ON_FAILURE",
          "deployment": "",
          "attributes": {},
          "threadId": ""
        }
      ],
      "tags": {}
    },
    "media": {
      "onlyListedCodecs": false,
      "codecs": [],
      "dropAudioDuringDtmf": false
    },
    "krispEnabled": true,
    "mediaEncryption": "SIP_MEDIA_ENCRYPT_DISABLE",
    "createdAt": "2025-11-10T17:22:05Z",
    "updatedAt": "2025-11-10T17:22:05Z"
  }
}

```

## Delete dispatch rule

`DELETE /v0/projects/{projectId}/sip/dispatch-rules/{dispatchRuleId}`

Deletes a dispatch rule.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`dispatchRuleId`** _(string)_: The ID of the dispatch rule (`SDR_...`).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/dispatch-rules/${DISPATCH_RULE_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```
