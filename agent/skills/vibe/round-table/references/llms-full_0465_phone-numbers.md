
## Phone numbers

## Overview

Use these endpoints to search for, buy, and manage phone numbers from LiveKit. To find a number, search the numbers for sale in a country, then buy one. For more about LiveKit phone numbers, see [Phone numbers](https://docs.livekit.io/telephony/start/phone-numbers.md).

A number that you buy adds to the bill of the project. When you release a number before the end of the month, LiveKit bills it for the full month. For prices, see [LiveKit Telephony pricing](https://livekit.com/pricing#telephony).

To use a number from another SIP provider, add it to an [inbound trunk](https://docs.livekit.io/reference/api/projects/inbound-trunks.md) instead.

A [dispatch rule](https://docs.livekit.io/reference/api/projects/dispatch-rules.md) sends the calls that a number receives to a room.

Searching, listing, and getting numbers need the Read role on the project. Buying, updating, and releasing numbers need the Write role.

To call these endpoints from the CLI, use the `lk number` commands, for example `lk number list`.

## List phone numbers

`GET /v0/projects/{projectId}/phone-numbers`

Lists the phone numbers of the project, newest first.

Returns a list of [PhoneNumber](https://docs.livekit.io/reference/telephony/phone-numbers-api.md#phonenumber) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`statuses`** _(Array<PhoneNumberStatus>)_ (optional): Returns only the numbers in one of these statuses. When empty, returns the active numbers.

To learn more, see [PhoneNumberStatus](https://docs.livekit.io/reference/telephony/phone-numbers-api.md#phonenumberstatus).

- **`sipDispatchRuleId`** _(string)_ (optional): The ID of a dispatch rule (`SDR_...`). Returns only the numbers of this rule.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "PN_PPN_7kWq2mRtXv4N",
      "name": "Support line",
      "e164Format": "+14155550123",
      "countryCode": "US",
      "areaCode": "415",
      "numberType": "PHONE_NUMBER_TYPE_LOCAL",
      "locality": "San Francisco",
      "region": "CA",
      "spamScore": 0,
      "capabilities": [
        "voice"
      ],
      "status": "PHONE_NUMBER_STATUS_ACTIVE",
      "inboundStatus": "PHONE_NUMBER_IN_STATUS_ACTIVE",
      "outboundStatus": "PHONE_NUMBER_OUT_STATUS_ACTIVE",
      "assignedAt": "2025-11-10T17:22:05Z",
      "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
      "sipDispatchRuleIds": [
        "SDR_Hq3tVnL8bKpZ"
      ]
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Purchase phone number

`POST /v0/projects/{projectId}/phone-numbers`

Buys a phone number for the project. The number then appears in `ListPhoneNumbers`. A number that someone else bought first fails with `AlreadyExists`, and a project at its phone number limit fails with `FailedPrecondition`.

Returns the [PhoneNumber](https://docs.livekit.io/reference/telephony/phone-numbers-api.md#phonenumber) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`phoneNumber`** _(string)_ (optional): The phone number to buy, in E.164 format, such as `+14155550100`, from `SearchPhoneNumbers`. Required.

- **`sipDispatchRuleId`** _(string)_ (optional): The ID of a dispatch rule (`SDR_...`). When set, the API adds the number to this rule.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "phoneNumber": "+14155550123",
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ"
  }'

```

**Response**

```json
{
  "phoneNumber": {
    "id": "PN_PPN_7kWq2mRtXv4N",
    "name": "Support line",
    "e164Format": "+14155550123",
    "countryCode": "US",
    "areaCode": "415",
    "numberType": "PHONE_NUMBER_TYPE_LOCAL",
    "locality": "San Francisco",
    "region": "CA",
    "spamScore": 0,
    "capabilities": [
      "voice"
    ],
    "status": "PHONE_NUMBER_STATUS_ACTIVE",
    "inboundStatus": "PHONE_NUMBER_IN_STATUS_ACTIVE",
    "outboundStatus": "PHONE_NUMBER_OUT_STATUS_ACTIVE",
    "assignedAt": "2025-11-10T17:22:05Z",
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
    "sipDispatchRuleIds": [
      "SDR_Hq3tVnL8bKpZ"
    ]
  }
}

```

## Get phone number

`GET /v0/projects/{projectId}/phone-numbers/{phoneNumberId}`

Returns a phone number of the project.

Returns the [PhoneNumber](https://docs.livekit.io/reference/telephony/phone-numbers-api.md#phonenumber) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`phoneNumberId`** _(string)_: The ID of the phone number (`PN_...`), or the number in E.164 format, such as `+14155550100`.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers/${PHONE_NUMBER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "phoneNumber": {
    "id": "PN_PPN_7kWq2mRtXv4N",
    "name": "Support line",
    "e164Format": "+14155550123",
    "countryCode": "US",
    "areaCode": "415",
    "numberType": "PHONE_NUMBER_TYPE_LOCAL",
    "locality": "San Francisco",
    "region": "CA",
    "spamScore": 0,
    "capabilities": [
      "voice"
    ],
    "status": "PHONE_NUMBER_STATUS_ACTIVE",
    "inboundStatus": "PHONE_NUMBER_IN_STATUS_ACTIVE",
    "outboundStatus": "PHONE_NUMBER_OUT_STATUS_ACTIVE",
    "assignedAt": "2025-11-10T17:22:05Z",
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
    "sipDispatchRuleIds": [
      "SDR_Hq3tVnL8bKpZ"
    ]
  }
}

```

## Update phone number

`PATCH /v0/projects/{projectId}/phone-numbers/{phoneNumberId}`

Renames a phone number, or adds it to a dispatch rule. To remove a number from a rule, remove its ID from the `trunkIds` of the rule with `UpdateDispatchRule`.

Returns the [PhoneNumber](https://docs.livekit.io/reference/telephony/phone-numbers-api.md#phonenumber) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`phoneNumberId`** _(string)_: The ID of the phone number (`PN_...`), or the number in E.164 format, such as `+14155550100`.

**Request body**

- **`name`** _(string)_ (optional): The new name of the number. When unset, the name doesn't change.

- **`sipDispatchRuleId`** _(string)_ (optional): The ID of a dispatch rule (`SDR_...`) to add the number to. When unset, the rules of the number don't change.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers/${PHONE_NUMBER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Main support line"
  }'

```

**Response**

```json
{
  "phoneNumber": {
    "id": "PN_PPN_7kWq2mRtXv4N",
    "name": "Main support line",
    "e164Format": "+14155550123",
    "countryCode": "US",
    "areaCode": "415",
    "numberType": "PHONE_NUMBER_TYPE_LOCAL",
    "locality": "San Francisco",
    "region": "CA",
    "spamScore": 0,
    "capabilities": [
      "voice"
    ],
    "status": "PHONE_NUMBER_STATUS_ACTIVE",
    "inboundStatus": "PHONE_NUMBER_IN_STATUS_ACTIVE",
    "outboundStatus": "PHONE_NUMBER_OUT_STATUS_ACTIVE",
    "assignedAt": "2025-11-10T17:22:05Z",
    "sipDispatchRuleId": "SDR_Hq3tVnL8bKpZ",
    "sipDispatchRuleIds": [
      "SDR_Hq3tVnL8bKpZ"
    ]
  }
}

```

## Release phone number

`DELETE /v0/projects/{projectId}/phone-numbers/{phoneNumberId}`

Releases a phone number. The project loses the number, and the API removes it from each dispatch rule.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`phoneNumberId`** _(string)_: The ID of the phone number (`PN_...`), or the number in E.164 format, such as `+14155550100`.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers/${PHONE_NUMBER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Search phone numbers

`GET /v0/projects/{projectId}/phone-numbers:search`

Lists the phone numbers that are for sale in a country. The list is always one page.

Returns a list of [PhoneNumber](https://docs.livekit.io/reference/telephony/phone-numbers-api.md#phonenumber) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`countryCode`** _(string)_ (optional): The country, as an ISO 3166-1 alpha-2 code, such as `US`. Required.

- **`areaCode`** _(string)_ (optional): The area code, such as `415`. When empty, returns numbers from any area code.

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/phone-numbers:search" \
  -G \
  --data-urlencode "countryCode=US" \
  --data-urlencode "areaCode=415" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "",
      "name": "",
      "e164Format": "+14155550164",
      "countryCode": "USA",
      "areaCode": "415",
      "numberType": "PHONE_NUMBER_TYPE_LOCAL",
      "locality": "San Francisco",
      "region": "CA",
      "spamScore": 0,
      "capabilities": [
        "voice"
      ],
      "status": "PHONE_NUMBER_STATUS_ACTIVE",
      "inboundStatus": "PHONE_NUMBER_IN_STATUS_UNSPECIFIED",
      "outboundStatus": "PHONE_NUMBER_OUT_STATUS_UNSPECIFIED",
      "sipDispatchRuleId": "",
      "sipDispatchRuleIds": []
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```
