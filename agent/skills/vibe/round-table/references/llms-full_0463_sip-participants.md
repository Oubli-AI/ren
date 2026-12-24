
## SIP participants

## Overview

A SIP participant is a LiveKit participant that represents a caller or callee in a phone call. Your agent and the other participants in the room hear and talk to them as they would any other participant. LiveKit creates a SIP participant for each inbound call. To place an outbound call, create one through an [outbound trunk](https://docs.livekit.io/reference/api/projects/outbound-trunks.md). To send a call to another number, transfer the participant. For more about outbound calls and transfers, see [Outbound calls](https://docs.livekit.io/telephony/making-calls/outbound-calls.md) and [Call transfers](https://docs.livekit.io/telephony/features/transfers.md).

These endpoints need the Write role on the project.

To call these endpoints from the CLI, use the `lk sip participant create` and `lk sip participant transfer` commands.

## Create SIP participant

`POST /v0/projects/{projectId}/sip/participants`

Calls a phone number or a SIP user through an outbound trunk, and adds the call to a room as a SIP participant. The call goes to the host of the outbound trunk, so a `sipCallTo` that is a full SIP URI is rejected. With `waitUntilAnswered`, the call returns when the far end answers, up to `ringingTimeout`, which can then be at most 75 seconds. When the far end refuses the call, such as with 486 Busy Here, the call fails with `FailedPrecondition`, and the error has its SIP status as a `livekit.SIPStatus` detail.

Returns the [SIPParticipantInfo](https://docs.livekit.io/reference/telephony/sip-api.md#sipparticipantinfo) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`participant`** _(CreateSIPParticipantRequest)_ (optional): The `participant` value.

To learn more, see [CreateSIPParticipantRequest](https://docs.livekit.io/reference/telephony/sip-api.md#createsipparticipant).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/participants" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "participant": {
      "sipTrunkId": "ST_Lb6sQv2JhYfE",
      "sipCallTo": "+14155550142",
      "roomName": "support-4821",
      "participantIdentity": "caller-4821",
      "participantName": "Alex Rivera",
      "waitUntilAnswered": true
    }
  }'

```

**Response**

```json
{
  "participant": {
    "participantId": "PA_LY3m8dJJVq0Q",
    "participantIdentity": "caller-4821",
    "roomName": "support-4821",
    "sipCallId": "SCL_Yt5nGw8cKr2D"
  }
}

```

## Transfer SIP participant

`POST /v0/projects/{projectId}/sip/participants:transfer`

Transfers the call of a SIP participant to another phone number or SIP URI, and returns when the transfer ends. Its `ringingTimeout` can be at most 75 seconds. A transfer that fails, such as one that nobody answers, fails with `FailedPrecondition`, and the error has a `livekit.SIPTransferError` detail with the reason.

Returns the [TransferSIPParticipantResponse](https://docs.livekit.io/reference/telephony/sip-api.md#transfersipparticipantresponse) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`transfer`** _(TransferSIPParticipantRequest)_ (optional): The `transfer` value.

To learn more, see [TransferSIPParticipantRequest](https://docs.livekit.io/reference/telephony/sip-api.md#transfersipparticipant).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/participants:transfer" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "transfer": {
      "roomName": "support-4821",
      "participantIdentity": "caller-4821",
      "transferTo": "tel:+14155550177"
    }
  }'

```

**Response**

```json
{
  "transfer": {
    "transferId": "STR_Mz4hBq7sVx9P",
    "status": "STS_TRANSFER_SUCCESSFUL",
    "reason": "STR_COMPLETED",
    "sipStatus": {
      "code": "SIP_STATUS_OK",
      "status": "OK"
    }
  }
}

```
