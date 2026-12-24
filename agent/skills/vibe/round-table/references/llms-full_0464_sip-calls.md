
## SIP calls

## Overview

A SIP call is a phone call that LiveKit connects to a room. Its ID starts with `SCL_`. The packet capture (PCAP) of a call contains the SIP messages of the call and the headers of its audio packets. It doesn't contain the audio. Use the PCAP to find out why a call failed. To learn how to read one, see [Working with PCAPs](https://docs.livekit.io/reference/telephony/troubleshooting.md#pcaps).

This endpoint needs the Admin role on the project.

> 🔥 **PCAPs contain personally identifiable information**
> 
> The SIP headers in a PCAP can contain personally identifiable information (PII), such as the phone numbers of the people on the call. The download URL needs no credentials, so anyone who has it can download the PCAP until the URL expires. Use this data only for the task at hand. Don't log the URL, and don't copy the PCAP into other tools or share it.

To find the ID of a call, read the `sipCallId` field in the response when you [create a SIP participant](https://docs.livekit.io/reference/api/projects/sip-participants.md#create-sip-participant), or read the `sip.callID` [attribute](https://docs.livekit.io/reference/telephony/sip-participant.md#sip-attributes) of a SIP participant.

To call this endpoint from the CLI, use the `lk sip call pcap` command.

## Get SIP call PCAP URL

`GET /v0/projects/{projectId}/sip/calls/{sipCallId}/pcap-url`

Returns a short-lived signed URL to download the PCAP of a SIP call: a packet capture of its SIP signaling. LiveKit uploads the PCAP after the call ends, which can take a few minutes. Not every call has one: LiveKit keeps no PCAP of a call that must be secure, as in a PCI project, or of a call that ends before any SIP signaling. A call that is unknown, that has no PCAP, or whose PCAP has not arrived yet returns `NotFound`. When a PCAP that you expect is missing, read again a few minutes later. LiveKit deletes a PCAP 60 days after the call. A URL that you ask for at about that time may no longer download the file.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`sipCallId`** _(string)_: The ID of the SIP call (`SCL_...`), as `sipCallId` of a SIP participant gives it.

**Query parameters**

- **`expirySeconds`** _(integer)_ (optional): The time that the URL stays valid, in seconds. Defaults to 900 (15 minutes) when unset or 0. The API clamps a larger value to 900, with no error. `expiresAt` gives the expiry that the API granted.

**Response fields**

- **`url`** _(string)_: A signed URL that downloads the PCAP file. The URL needs no credentials and is valid until `expiresAt`.

- **`expiresAt`** _(timestamp)_: The time that the URL stops working: the time of the request plus the granted expiry, after the 15-minute clamp.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sip/calls/${SIP_CALL_ID}/pcap-url" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "url": "https://axexamplens.objectstorage.us-ashburn-1.oci.customer-oci.com/p/Zk3vQ8mT1xYw6RbN9cLd4HsJ7pFg2KeUa5XoVtBqWnE/n/axexamplens/b/example-bucket/o/p_f9779j5lpvh/SCL_Yt5nGw8cKr2D.pcap",
  "expiresAt": "2026-01-15T02:00:00Z"
}

```
