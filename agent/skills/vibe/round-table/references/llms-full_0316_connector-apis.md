
## Connector APIs

## Overview

LiveKit provides built-in APIs for integrating WhatsApp and Twilio voice calls with LiveKit rooms. Connector clients are available in the following SDKs:

- [Node.js Connector client](https://docs.livekit.io/reference/server-sdk-js/classes/ConnectorClient.html)
- [Python Connector client](https://docs.livekit.io/reference/python/livekit/api/connector_service.html)
- [Ruby Connector client](https://github.com/livekit/server-sdk-ruby/blob/main/lib/livekit/connector_service_client.rb)
- [Go Connector client](https://pkg.go.dev/github.com/livekit/server-sdk-go/v2#ConnectorClient)
- [Kotlin Connector client](https://github.com/livekit/server-sdk-kotlin/blob/main/src/main/kotlin/io/livekit/server/ConnectorServiceClient.kt)
- [Rust Connector client](https://github.com/livekit/rust-sdks/blob/main/livekit-api/src/services/connector.rs)

> ❗ **Important**
> 
> Requests to the connector APIs require the appropriate credentials for the connector you're using.

To learn more about connector integrations, see [Connectors](https://docs.livekit.io/telephony/connectors.md).

## Installation

**Node.js**:

```bash
npm install livekit-server-sdk

```

---

**Python**:

```bash
pip install livekit-api

```

---

**Ruby**:

```bash
gem install livekit-server-sdk

```

---

**Go**:

```bash
go get github.com/livekit/server-sdk-go/v2

```

---

**Kotlin**:

```kotlin
// build.gradle.kts
dependencies {
    implementation("io.livekit:livekit-server:0.13.0")
}

```

---

**Rust**:

```toml
# Cargo.toml
[dependencies]
livekit-api = { version = "0.4", features = ["services-tokio", "native-tls"] }

```

## Creating a client

Create a `LiveKitAPI` client with your LiveKit server URL and API credentials, then access the connector service through the `connector` accessor:

**Node.js**:

```typescript
import { LiveKitAPI } from 'livekit-server-sdk';

// Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment
const api = new LiveKitAPI();
// Access the connector service via api.connector

```

---

**Python**:

```python
from livekit import api

# Uses LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET env vars
lkapi = api.LiveKitAPI()
# Access the connector service via lkapi.connector

```

---

**Ruby**:

```ruby
require 'livekit'

# Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment
lkapi = LiveKit::LiveKitAPI.new
# Access the connector service via lkapi.connector

```

---

**Go**:

```go
import (
    lksdk "github.com/livekit/server-sdk-go/v2"
)

// Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment
api, err := lksdk.NewLiveKitAPI()
if err != nil {
    // Handle error
}
// Access the connector service via api.Connector()

```

---

**Kotlin**:

```kotlin
import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(
    host = System.getenv("LIVEKIT_URL"),
    apiKey = System.getenv("LIVEKIT_API_KEY"),
    secret = System.getenv("LIVEKIT_API_SECRET"),
)
// Access the connector service via api.connector

```

---

**Rust**:

```rust
use livekit_api::services::LiveKitApi;

// Reads LIVEKIT_API_KEY and LIVEKIT_API_SECRET from the environment.
// A wss:// URL is converted to https:// internally.
let api = LiveKitApi::new(&std::env::var("LIVEKIT_URL")?)?;
// Access the connector service via api.connector()

```

### Constructor parameters

> 💡 **Authentication parameters**
> 
> You can find your LiveKit server URL, API key, and secret key on the [API keys page](https://cloud.livekit.io/projects/p_/settings/keys) by selecting an **API key**. Or create a new API key by selecting **Create key**. Connectors are available in LiveKit Cloud only.

**Node.js**:

- **`host`** _(string)_: URL of your LiveKit server. For example, `https://your-project-subdomain.livekit.cloud`.

- **`apiKey`** _(string)_ (optional): API key for authentication. Falls back to `LIVEKIT_API_KEY` environment variable.

- **`secret`** _(string)_ (optional): Secret key for authentication. Falls back to `LIVEKIT_API_SECRET` environment variable.

- **`options`** _(ClientOptions)_ (optional): Client options. Supports `requestTimeout` (in seconds) for all server requests.

---

**Python**:

- **`url`** _(string)_ (optional): URL of your LiveKit server. Falls back to `LIVEKIT_URL` environment variable.

- **`api_key`** _(string)_ (optional): API key for authentication. Falls back to `LIVEKIT_API_KEY` environment variable.

- **`api_secret`** _(string)_ (optional): Secret key for authentication. Falls back to `LIVEKIT_API_SECRET` environment variable.

- **`timeout`** _(aiohttp.ClientTimeout)_ (optional): Request timeout. Default: 60 seconds.

- **`session`** _(aiohttp.ClientSession)_ (optional): An existing `aiohttp.ClientSession` to use for requests. If not provided, a new session is created.

---

**Ruby**:

- **`url`** _(String)_ (optional): URL of your LiveKit server. Falls back to the `LIVEKIT_URL` environment variable.

- **`api_key`** _(String)_ (optional): API key for authentication. Falls back to the `LIVEKIT_API_KEY` environment variable.

- **`api_secret`** _(String)_ (optional): Secret key for authentication. Falls back to the `LIVEKIT_API_SECRET` environment variable.

---

**Go**:

- **`url`** _(string)_: URL of your LiveKit server. For example, `https://your-project-subdomain.livekit.cloud`.

- **`apiKey`** _(string)_: API key for authentication.

- **`secretKey`** _(string)_: Secret key for authentication.

- **`opts`** _(...twirp.ClientOption)_ (optional): Optional Twirp client options for advanced configuration.

---

**Kotlin**:

- **`host`** _(String)_: URL of your LiveKit server. Must use `http://` or `https://` scheme.

- **`apiKey`** _(String)_: API key for authentication.

- **`secret`** _(String)_: Secret key for authentication.

- **`okHttpSupplier`** _(Supplier<OkHttpClient>)_ (optional): Custom OkHttpClient supplier for advanced HTTP configuration. Defaults to `OkHttpFactory()`.

---

**Rust**:

- **`host`** _(&str)_: URL of your LiveKit server. Must use `http://` or `https://` scheme.

- **`api_key`** _(&str)_: API key for authentication.

- **`api_secret`** _(&str)_: Secret key for authentication.

## WhatsApp Connector APIs

The [WhatsApp Connector](https://docs.livekit.io/telephony/connectors/whatsapp.md) APIs allow you to initiate, accept, connect, and disconnect WhatsApp voice calls.

Requests to the WhatsApp Connector API require appropriate WhatsApp Business API credentials from Meta. You must provide a valid WhatsApp API key (access token) for all operations.

> 💡 **Tip**
> 
> All RPC definitions and options can be found on [GitHub](https://github.com/livekit/protocol/blob/main/protobufs/livekit_connector_whatsapp.proto).

### DialWhatsAppCall

Create an outbound WhatsApp call from your business phone number to a user's WhatsApp phone number.

Returns [DialWhatsAppCallResponse](#dialwhatsappcallresponse).

**Node.js**:

```typescript
const dialRes = await api.connector.dialWhatsAppCall({
  whatsappPhoneNumberId: process.env.WHATSAPP_PHONE_NUMBER_ID!,
  whatsappToPhoneNumber: process.env.WHATSAPP_TO_PHONE_NUMBER!,
  whatsappCloudApiVersion: '27.0',
  whatsappApiKey: process.env.WHATSAPP_API_KEY!,
  destinationCountry: 'US',
  roomName: 'whatsapp-connector-test',
  participantIdentity: 'test-identity',
  participantName: 'test-user',
  agents: [{ agentName: 'my-agent' }],
});

```

---

**Python**:

```python
from livekit import api
from livekit.protocol.agent_dispatch import RoomAgentDispatch

dial_res = await lkapi.connector.dial_whatsapp_call(
    api.DialWhatsAppCallRequest(
        whatsapp_phone_number_id=os.environ["WHATSAPP_PHONE_NUMBER_ID"],
        whatsapp_to_phone_number=os.environ["WHATSAPP_TO_PHONE_NUMBER"],
        whatsapp_cloud_api_version="27.0",
        whatsapp_api_key=os.environ["WHATSAPP_API_KEY"],
        destination_country="US",
        room_name="whatsapp-connector-test",
        participant_identity="test-identity",
        participant_name="test-user",
        agents=[RoomAgentDispatch(agent_name="my-agent")],
    )
)

```

---

**Ruby**:

```ruby
dial_res = lkapi.connector.dial_whatsapp_call(
  LiveKit::Proto::DialWhatsAppCallRequest.new(
    whatsapp_phone_number_id: ENV["WHATSAPP_PHONE_NUMBER_ID"],
    whatsapp_to_phone_number: ENV["WHATSAPP_TO_PHONE_NUMBER"],
    whatsapp_cloud_api_version: "27.0",
    whatsapp_api_key: ENV["WHATSAPP_API_KEY"],
    destination_country: "US",
    room_name: "whatsapp-connector-test",
    participant_identity: "test-identity",
    participant_name: "test-user",
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: "my-agent")],
  ),
)

```

---

**Go**:

```go
dialRes, err := api.Connector().DialWhatsAppCall(ctx, &livekit.DialWhatsAppCallRequest{
    WhatsappPhoneNumberId:   os.Getenv("WHATSAPP_PHONE_NUMBER_ID"),
    WhatsappToPhoneNumber:   os.Getenv("WHATSAPP_TO_PHONE_NUMBER"),
    WhatsappCloudApiVersion: "27.0",
    WhatsappApiKey:          os.Getenv("WHATSAPP_API_KEY"),
    DestinationCountry:      "US",
    RoomName:                "whatsapp-connector-test",
    ParticipantIdentity:     "test-identity",
    ParticipantName:         "test-user",
    Agents: []*livekit.RoomAgentDispatch{
        {AgentName: "my-agent"},
    },
})

```

---

**Kotlin**:

```kotlin
import io.livekit.server.WhatsAppCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch

val dialResponse = api.connector.dialWhatsAppCall(
    whatsappPhoneNumberId = System.getenv("WHATSAPP_PHONE_NUMBER_ID"),
    whatsappToPhoneNumber = System.getenv("WHATSAPP_TO_PHONE_NUMBER"),
    whatsappApiKey = System.getenv("WHATSAPP_API_KEY"),
    whatsappCloudApiVersion = "27.0",
    options = WhatsAppCallOptions(
        destinationCountry = "US",
        roomName = "whatsapp-connector-test",
        participantIdentity = "test-identity",
        participantName = "test-user",
        agents = listOf(
            RoomAgentDispatch.newBuilder()
                .setAgentName("my-agent")
                .build(),
        ),
    ),
).execute()

```

---

**Rust**:

```rust
use livekit_api::services::connector::DialWhatsAppCallOptions;
use livekit_protocol::RoomAgentDispatch;

let dial_res = api
    .connector()
    .dial_whatsapp_call(
        env::var("WHATSAPP_PHONE_NUMBER_ID")?,
        env::var("WHATSAPP_TO_PHONE_NUMBER")?,
        env::var("WHATSAPP_API_KEY")?,
        "27.0",
        DialWhatsAppCallOptions {
            destination_country: Some("US".into()),
            room_name: Some("whatsapp-connector-test".into()),
            participant_identity: Some("test-identity".into()),
            participant_name: Some("test-user".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

```

- **`whatsapp_phone_number_id`** _(string)_: WhatsApp Business phone number ID of the business that is initiating the call. To learn more, see [Retrieve Phone Numbers](https://developers.facebook.com/docs/whatsapp/business-management-api/manage-phone-numbers).

- **`whatsapp_to_phone_number`** _(string)_: Phone number of the WhatsApp user to call. Must include the country code without the leading `+`.

- **`whatsapp_api_key`** _(string)_: Meta API key (access token). To learn more, see [Generate an access token](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/#step-2--generate-an-access-token).

- **`whatsapp_cloud_api_version`** _(string)_: WhatsApp Cloud API version, for example, `23.0`, `24.0`, `25.0`, `26.0`, or `27.0`.

- **`whatsapp_biz_opaque_callback_data`** _(string)_ (optional): An arbitrary string you can pass in that is useful for tracking and logging purposes.

- **`room_name`** _(string)_ (optional): Name of the LiveKit room the participant should be connected to. If not specified, the room name is autogenerated.

- **`agents`** _(array<RoomAgentDispatch>)_ (optional): Agents to dispatch to the room for the call. To learn more about this parameter, see [RoomAgentDispatch](https://docs.livekit.io/reference/server/server-apis.md#roomagentdispatch).

- **`participant_identity`** _(string)_ (optional): Identity of the participant in LiveKit room.

- **`participant_name`** _(string)_ (optional): Name of the participant in LiveKit room.

- **`participant_metadata`** _(string)_ (optional): User-defined metadata. Attached to created participant in the room.

- **`participant_attributes`** _(map<string, string>)_ (optional): User-defined attributes. Attached to created participant in the room.

- **`destination_country`** _(string)_ (optional): Country where the call terminates as [ISO 3166-1 alpha-2](https://en.wikipedia.org/wiki/ISO_3166-1_alpha-2), for example, `US`, `GB`, or `IN`. Used by the LiveKit infrastructure to route calls. To learn more, see region pinning for [outbound calls](https://docs.livekit.io/telephony/features/region-pinning.md#outbound-calls).

- **`ringing_timeout`** _(Duration)_ (optional): Maximum time to wait for the callee to answer the call.

### AcceptWhatsAppCall

Accept an inbound WhatsApp call from a user.

Returns [AcceptWhatsAppCallResponse](#acceptwhatsappcallresponse).

**Node.js**:

```typescript
import { SessionDescription } from '@livekit/protocol';

const res = await api.connector.acceptWhatsAppCall({
  whatsappPhoneNumberId: process.env.WHATSAPP_PHONE_NUMBER_ID!,
  whatsappApiKey: process.env.WHATSAPP_API_KEY!,
  whatsappCloudApiVersion: '27.0',
  whatsappCallId: callId, // from the Meta webhook
  sdp: new SessionDescription({
    type: 'offer',
    sdp: sdpFromWebhook,
  }),
  roomName: 'my-room',
  agents: [{ agentName: 'my-agent' }],
});

```

---

**Python**:

```python
from livekit import api
from livekit.protocol.rtc import SessionDescription

res = await lkapi.connector.accept_whatsapp_call(
    api.AcceptWhatsAppCallRequest(
        whatsapp_phone_number_id=os.environ["WHATSAPP_PHONE_NUMBER_ID"],
        whatsapp_api_key=os.environ["WHATSAPP_API_KEY"],
        whatsapp_cloud_api_version="27.0",
        whatsapp_call_id=call_id,  # from the Meta webhook
        sdp=SessionDescription(
            type="offer",
            sdp=sdp_from_webhook,
        ),
        room_name="my-room",
        agents=[api.RoomAgentDispatch(agent_name="my-agent")],
    )
)

```

---

**Ruby**:

```ruby
res = lkapi.connector.accept_whatsapp_call(
  LiveKit::Proto::AcceptWhatsAppCallRequest.new(
    whatsapp_phone_number_id: ENV["WHATSAPP_PHONE_NUMBER_ID"],
    whatsapp_api_key: ENV["WHATSAPP_API_KEY"],
    whatsapp_cloud_api_version: "27.0",
    whatsapp_call_id: call_id, # from the Meta webhook
    sdp: LiveKit::Proto::SessionDescription.new(
      type: "offer",
      sdp: sdp_from_webhook,
    ),
    room_name: "my-room",
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: "my-agent")],
  ),
)

```

---

**Go**:

```go
res, err := api.Connector().AcceptWhatsAppCall(ctx, &livekit.AcceptWhatsAppCallRequest{
    WhatsappPhoneNumberId:   os.Getenv("WHATSAPP_PHONE_NUMBER_ID"),
    WhatsappApiKey:          os.Getenv("WHATSAPP_API_KEY"),
    WhatsappCloudApiVersion: "27.0",
    WhatsappCallId:          callId, // from the Meta webhook
    Sdp: &livekit.SessionDescription{
        Type: "offer",
        Sdp:  sdpFromWebhook,
    },
    RoomName: "my-room",
    Agents: []*livekit.RoomAgentDispatch{
        {AgentName: "my-agent"},
    },
})

```

---

**Kotlin**:

```kotlin
import io.livekit.server.WhatsAppCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch
import livekit.LivekitRtc.SessionDescription

val res = api.connector.acceptWhatsAppCall(
    whatsappPhoneNumberId = System.getenv("WHATSAPP_PHONE_NUMBER_ID"),
    whatsappApiKey = System.getenv("WHATSAPP_API_KEY"),
    whatsappCloudApiVersion = "27.0",
    whatsappCallId = callId, // from the Meta webhook
    sdp = SessionDescription.newBuilder()
        .setType("offer")
        .setSdp(sdpFromWebhook)
        .build(),
    options = WhatsAppCallOptions(
        roomName = "my-room",
        agents = listOf(
            RoomAgentDispatch.newBuilder()
                .setAgentName("my-agent")
                .build(),
        ),
    ),
).execute()

```

---

**Rust**:

```rust
use livekit_api::services::connector::AcceptWhatsAppCallOptions;
use livekit_protocol::{RoomAgentDispatch, SessionDescription};

let res = api
    .connector()
    .accept_whatsapp_call(
        &std::env::var("WHATSAPP_PHONE_NUMBER_ID")?,
        &std::env::var("WHATSAPP_API_KEY")?,
        "26.0",
        call_id, // from the Meta webhook
        SessionDescription {
            r#type: "offer".into(),
            sdp: sdp_from_webhook,
            ..Default::default()
        },
        AcceptWhatsAppCallOptions {
            room_name: Some("my-room".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

```

- **`whatsapp_phone_number_id`** _(string)_: WhatsApp Business phone number ID of the business that is connecting the call.

- **`whatsapp_api_key`** _(string)_: The API key (access token) of the business that is connecting the call.

- **`whatsapp_cloud_api_version`** _(string)_: WhatsApp Cloud API version, for example, `23.0`, `24.0`, `25.0`, `26.0`, or `27.0`.

- **`whatsapp_call_id`** _(string)_: Call ID sent by Meta.

- **`whatsapp_biz_opaque_callback_data`** _(string)_ (optional): An arbitrary string you can pass in that is useful for tracking and logging purposes.

- **`sdp`** _(SessionDescription)_: [SDP](https://docs.livekit.io/telephony/connectors/whatsapp.md#sdp) offer from Meta in the `call connect` webhook.

- **`room_name`** _(string)_ (optional): Name of the LiveKit room to connect this participant to. If not specified, the room name is autogenerated.

- **`participant_identity`** _(string)_ (optional): Identity of the participant in the LiveKit room.

- **`participant_name`** _(string)_ (optional): Name of the participant in the LiveKit room.

- **`participant_metadata`** _(string)_ (optional): User-defined metadata. Attached to created participant in the room.

- **`participant_attributes`** _(map<string, string>)_ (optional): User-defined attributes. Attached to created participant in the room.

- **`destination_country`** _(string)_ (optional): Country where the call terminates as [ISO 3166-1 alpha-2](https://en.wikipedia.org/wiki/ISO_3166-1_alpha-2), for example, `US`, `GB`, or `IN`. Used by the LiveKit infrastructure to route calls. To learn more, see [region pinning for outbound calls](https://docs.livekit.io/telephony/features/region-pinning.md#outbound-calls).

- **`ringing_timeout`** _(Duration)_ (optional): Maximum time to wait for the callee to answer the call.

- **`wait_until_answered`** _(bool)_ (optional): Wait for the call to be answered before returning.

### ConnectWhatsAppCall

Connect an active WhatsApp call by providing the answer SDP from Meta's webhook.

Returns [ConnectWhatsAppCallResponse](#connectwhatsappcallresponse).

**Node.js**:

```typescript
import { SessionDescription } from '@livekit/protocol';

await api.connector.connectWhatsAppCall(
  callId, // from the Meta webhook
  new SessionDescription({
    type: 'answer',
    sdp: sdpFromWebhook,
  }),
);

```

---

**Python**:

```python
from livekit import api
from livekit.protocol.rtc import SessionDescription

await lkapi.connector.connect_whatsapp_call(
    api.ConnectWhatsAppCallRequest(
        whatsapp_call_id=call_id,  # from the Meta webhook
        sdp=SessionDescription(
            type="answer",
            sdp=sdp_from_webhook,
        ),
    )
)

```

---

**Ruby**:

```ruby
lkapi.connector.connect_whatsapp_call(
  LiveKit::Proto::ConnectWhatsAppCallRequest.new(
    whatsapp_call_id: call_id, # from the Meta webhook
    sdp: LiveKit::Proto::SessionDescription.new(
      type: "answer",
      sdp: sdp_from_webhook,
    ),
  ),
)

```

---

**Go**:

```go
res, err := api.Connector().ConnectWhatsAppCall(ctx, &livekit.ConnectWhatsAppCallRequest{
    WhatsappCallId: callId, // from the Meta webhook
    Sdp: &livekit.SessionDescription{
        Type: "answer",
        Sdp:  sdpFromWebhook,
    },
})

```

---

**Kotlin**:

```kotlin
import livekit.LivekitRtc.SessionDescription

val res = api.connector.connectWhatsAppCall(
    whatsappCallId = callId, // from the Meta webhook
    sdp = SessionDescription.newBuilder()
        .setType("answer")
        .setSdp(sdpFromWebhook)
        .build(),
).execute()

```

---

**Rust**:

```rust
use livekit_protocol::SessionDescription;

let res = api
    .connector()
    .connect_whatsapp_call(
        call_id, // from the Meta webhook
        SessionDescription {
            r#type: "answer".into(),
            sdp: sdp_from_webhook,
            ..Default::default()
        },
    )
    .await?;

```

- **`whatsapp_call_id`** _(string)_: Call ID sent by Meta.

- **`sdp`** _(SessionDescription)_: [SDP](https://docs.livekit.io/telephony/connectors/whatsapp.md#sdp) answer from Meta in the `call connect` webhook.

- **`wait_until_answered`** _(bool)_ (optional): Wait for the call to be answered and audio to start streaming before returning. When unset, the API returns as soon as the SDP answer is accepted.

### DisconnectWhatsAppCall

Disconnect an active WhatsApp call.

Returns [DisconnectWhatsAppCallResponse](#disconnectwhatsappcallresponse).

**Node.js**:

```typescript
await api.connector.disconnectWhatsAppCall(
  dialRes.whatsappCallId,
  process.env.WHATSAPP_API_KEY!,
);

```

---

**Python**:

```python
from livekit import api

await lkapi.connector.disconnect_whatsapp_call(
    api.DisconnectWhatsAppCallRequest(
        whatsapp_call_id=dial_res.whatsapp_call_id,
        whatsapp_api_key=os.environ["WHATSAPP_API_KEY"],
    )
)

```

---

**Ruby**:

```ruby
lkapi.connector.disconnect_whatsapp_call(
  LiveKit::Proto::DisconnectWhatsAppCallRequest.new(
    whatsapp_call_id: dial_res.whatsapp_call_id,
    whatsapp_api_key: ENV["WHATSAPP_API_KEY"],
  ),
)

```

---

**Go**:

```go
_, err = api.Connector().DisconnectWhatsAppCall(ctx, &livekit.DisconnectWhatsAppCallRequest{
    WhatsappCallId: dialRes.WhatsappCallId,
    WhatsappApiKey: os.Getenv("WHATSAPP_API_KEY"),
})

```

---

**Kotlin**:

```kotlin
val disconnectResponse = api.connector.disconnectWhatsAppCall(
    whatsappCallId = dialResponse.body()!!.whatsappCallId,
    whatsappApiKey = System.getenv("WHATSAPP_API_KEY"),
).execute()

```

---

**Rust**:

```rust
use livekit_protocol as proto;

api.connector()
    .disconnect_whatsapp_call(
        &dial_res.whatsapp_call_id,
        env::var("WHATSAPP_API_KEY")?,
        proto::disconnect_whats_app_call_request::DisconnectReason::BusinessInitiated,
    )
    .await?;

```

- **`whatsapp_call_id`** _(string)_: Call ID sent by Meta.

- **`whatsapp_api_key`** _(string)_: The API key (access token) of the business that is disconnecting the call. Required when the disconnect reason is `BUSINESS_INITIATED`.

- **`disconnect_reason`** _(DisconnectReason)_ (optional): Reason the call is being disconnected: `BUSINESS_INITIATED` (default) or `USER_INITIATED`. In the Rust SDK this argument is required.

## Twilio Connector APIs

The [Twilio Connector](https://docs.livekit.io/telephony/connectors/twilio.md) APIs allow you to connect Twilio voice calls to LiveKit rooms.

Requests to the Twilio Connector API require valid Twilio credentials.

> 💡 **Tip**
> 
> All RPC definitions and options can be found on [GitHub](https://github.com/livekit/protocol/blob/main/protobufs/livekit_connector_twilio.proto).

### ConnectTwilioCall

Connect an inbound or outbound Twilio call to a LiveKit room.

Returns [ConnectTwilioCallResponse](#connecttwiliocallresponse).

**Node.js**:

```typescript
import { ConnectTwilioCallRequest_TwilioCallDirection } from '@livekit/protocol';

const res = await api.connector.connectTwilioCall({
  twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.OUTBOUND,
  roomName: 'twilio-connector-test',
  destinationCountry: 'US',
  participantIdentity: 'test',
  participantName: 'test',
  agents: [{ agentName: 'my-agent' }],
});

// Use res.connectUrl to configure a Twilio Media Stream

```

---

**Python**:

```python
from livekit import api
from livekit.protocol.agent_dispatch import RoomAgentDispatch

res = await lkapi.connector.connect_twilio_call(
    api.ConnectTwilioCallRequest(
        twilio_call_direction=api.ConnectTwilioCallRequest.TWILIO_CALL_DIRECTION_OUTBOUND,
        destination_country="US",
        room_name="twilio-connector-test",
        participant_identity="test",
        participant_name="test",
        agents=[RoomAgentDispatch(agent_name="my-agent")],
    )
)

# Use res.connect_url to configure a Twilio Media Stream

```

---

**Ruby**:

```ruby
res = lkapi.connector.connect_twilio_call(
  LiveKit::Proto::ConnectTwilioCallRequest.new(
    twilio_call_direction: LiveKit::Proto::ConnectTwilioCallRequest::TwilioCallDirection::TWILIO_CALL_DIRECTION_OUTBOUND,
    destination_country: "US",
    room_name: "twilio-connector-test",
    participant_identity: "test",
    participant_name: "test",
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: "my-agent")],
  ),
)

# Use res.connect_url to configure a Twilio Media Stream

```

---

**Go**:

```go
res, err := api.Connector().ConnectTwilioCall(ctx, &livekit.ConnectTwilioCallRequest{
    TwilioCallDirection: livekit.ConnectTwilioCallRequest_TWILIO_CALL_DIRECTION_OUTBOUND,
    DestinationCountry:  "US",
    RoomName:            "twilio-connector-test",
    ParticipantIdentity: "test",
    ParticipantName:     "test",
    Agents: []*livekit.RoomAgentDispatch{
        {AgentName: "my-agent"},
    },
})

// Use res.ConnectUrl to configure a Twilio Media Stream

```

---

**Kotlin**:

```kotlin
import io.livekit.server.TwilioCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch
import livekit.LivekitConnectorTwilio.ConnectTwilioCallRequest.TwilioCallDirection

val response = api.connector.connectTwilioCall(
    twilioCallDirection = TwilioCallDirection.TWILIO_CALL_DIRECTION_OUTBOUND,
    options = TwilioCallOptions(
        roomName = "twilio-connector-test",
        destinationCountry = "US",
        participantIdentity = "test",
        participantName = "test",
        agents = listOf(
            RoomAgentDispatch.newBuilder()
                .setAgentName("my-agent")
                .build(),
        ),
    ),
).execute()

// Use response.body()!!.connectUrl to configure a Twilio Media Stream

```

---

**Rust**:

```rust
use livekit_api::services::connector::ConnectTwilioCallOptions;
use livekit_protocol::{
    connect_twilio_call_request::TwilioCallDirection, RoomAgentDispatch,
};

let res = api
    .connector()
    .connect_twilio_call(
        TwilioCallDirection::Outbound,
        "twilio-connector-test",
        ConnectTwilioCallOptions {
            destination_country: Some("US".into()),
            participant_identity: Some("test".into()),
            participant_name: Some("test".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

// Use res.connect_url to configure a Twilio Media Stream

```

- **`twilio_call_direction`** _(TwilioCallDirection)_: Direction of the call. See [TwilioCallDirection](#twiliocalldirection).

- **`room_name`** _(string)_: Name of the LiveKit room to connect this call to.

- **`agents`** _(array<RoomAgentDispatch>)_ (optional): Agents to dispatch to the room for the call. To learn more about this parameter, see [RoomAgentDispatch](https://docs.livekit.io/reference/server/server-apis.md#roomagentdispatch).

- **`participant_identity`** _(string)_ (optional): Identity of the participant in the LiveKit room.

- **`participant_name`** _(string)_ (optional): Name of the participant in the LiveKit room.

- **`participant_metadata`** _(string)_ (optional): User-defined metadata. Attached to created participant in the room.

- **`participant_attributes`** _(map<string, string>)_ (optional): User-defined attributes. Attached to created participant in the room.

- **`destination_country`** _(string)_ (optional): Country where the call terminates as [ISO 3166-1 alpha-2](https://en.wikipedia.org/wiki/ISO_3166-1_alpha-2), for example, `US`, `GB`, or `IN`. Used by the LiveKit infrastructure to route calls. To learn more, see [region pinning for outbound calls](https://docs.livekit.io/telephony/features/region-pinning.md#outbound-calls).

## Types

The Connector service includes the following types.

### AcceptWhatsAppCallResponse

| Field | Type | Description |
| --- | --- | --- |
| room_name | string | The name of the LiveKit room that the call is connected to. |

### ConnectTwilioCallResponse

| Field | Type | Description |
| --- | --- | --- |
| connect_url | string | The websocket URL which Twilio media stream connects to. |

### ConnectWhatsAppCallResponse

Empty response. Returns successfully if the call was connected.

### DialWhatsAppCallResponse

| Field | Type | Description |
| --- | --- | --- |
| whatsapp_call_id | string | Call ID sent by Meta. |
| room_name | string | The name of the LiveKit room that the call is connected to. |

### DisconnectWhatsAppCallResponse

Empty response. Returns successfully if the call was disconnected.

### TwilioCallDirection

Enum. Valid values are as follows:

| Name | Value | Description |
| --- | --- | --- |
| TWILIO_CALL_DIRECTION_INBOUND | 0 | Call is inbound to LiveKit from Twilio. |
| TWILIO_CALL_DIRECTION_OUTBOUND | 1 | Call is outbound from LiveKit to Twilio. |

### WhatsAppCall

| Field | Type | Description |
| --- | --- | --- |
| whatsapp_call_id | string | The call ID from WhatsApp. |
| direction | [WhatsAppCallDirection](#whatsappcalldirection) | Direction of the call. See [WhatsAppCallDirection](#whatsappcalldirection). |

### WhatsAppCallDirection

Enum. Valid values are as follows:

| Name | Value | Description |
| --- | --- | --- |
| WHATSAPP_CALL_DIRECTION_INBOUND | 0 | User-initiated call where a WhatsApp user calls your business phone number. |
| WHATSAPP_CALL_DIRECTION_OUTBOUND | 2 | Business-initiated call where your app calls a WhatsApp user's phone number. |
