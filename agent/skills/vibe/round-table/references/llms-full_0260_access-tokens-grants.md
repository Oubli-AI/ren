
## Access tokens & grants

## Overview

For a LiveKit SDK to successfully connect to the server, it must pass an access token with the request. This token encodes the identity of a participant, name of the room, capabilities (for example, publishing audio, video, or data), and permissions (for example, permission to moderate a room). Access tokens are JWT-based and signed with your API secret to prevent forgery.

> 🔥 **Don't put PII in identity or room name**
> 
> Participant identity and room name are recorded in logs and traces throughout LiveKit and its infrastructure, and aren't removed by [PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md). Don't put personally identifiable information (such as real names, phone numbers, or email addresses) in these fields. Use an opaque identifier such as a UUID, and map it to user data in your own backend.

Access tokens also carry an expiration time, after which the server rejects connections with that token. Expiration time only impacts the initial connection, and not subsequent reconnects. To learn more, see [Token refresh](#token-refresh).

For guidance on generating tokens in your frontend or backend, see:

- **[Authentication overview](https://docs.livekit.io/frontends/build/authentication.md)**: Learn about `TokenSource` and the recommended authentication workflows.

- **[Custom token generation](https://docs.livekit.io/frontends/build/authentication/custom.md)**: Create tokens programmatically with server SDKs.

## Access token structure

Access tokens are JWTs that contain participant identity, room information, and permissions. When decoded, a token's payload includes standard JWT fields and LiveKit-specific grants.

The following example shows the decoded body of a join token:

```json
{
  "exp": 1621657263,
  "iss": "APIMmxiL8rquKztZEoZJV9Fb",
  "sub": "myidentity",
  "nbf": 1619065263,
  "video": {
    "room": "myroom",
    "roomJoin": true
  },
  "metadata": ""
}

```

| field | description |
| --- | --- |
| `exp` | Expiration time of token |
| `iss` | API key used to issue this token |
| `sub` | Unique identity for the participant |
| `nbf` | Start time that the token becomes valid |
| `video` | Video grant, including room permissions (see below) |
| `metadata` | Participant metadata |
| `attributes` | Participant attributes (key/value pairs of strings) |
| `sip` | SIP grant |

## Join limits

LiveKit Cloud validates the room and participant fields when a participant joins.

| Field | Maximum size |
| --- | --- |
| Room name | 256 UTF-8 bytes |
| Participant identity | 256 UTF-8 bytes |
| Participant display name | 256 UTF-8 bytes |
| Participant metadata | 512 KiB |

For the limits on attribute keys and values, see [Participant attributes](https://docs.livekit.io/transport/data/state/participant-attributes.md#size-limits).

## Grants and permissions

Grants define what a participant can do in a room or with LiveKit services. Tokens can include video grants, SIP grants, and room configurations.

### Video grant

Room permissions are specified in the `video` field of a decoded join token.

This field can contain one or more of the following properties. The default column shows the value the server uses when the token leaves the field out.

| field | type | default | description |
| --- | --- | --- | --- |
| `roomCreate` | boolean | `false` | Permission to create or delete rooms |
| `roomList` | boolean | `false` | Permission to list available rooms |
| `roomJoin` | boolean | `false` | Permission to join a room |
| `roomAdmin` | boolean | `false` | Permission to moderate a room |
| `roomRecord` | boolean | `false` | Permission to use Egress service |
| `ingressAdmin` | boolean | `false` | Permission to use Ingress service |
| `room` | string |  | Name of the room, required if join or admin is set |
| `canPublish` | boolean | `true` | Allow participant to publish tracks |
| `canPublishData` | boolean | Value of `canPublish` | Allow participant to publish data to the room |
| `canPublishSources` | string | All sources | Requires `canPublish` to be true. When set, only listed sources can be published. (camera, microphone, screen_share, screen_share_audio) |
| `canSubscribe` | boolean | `true` | Allow participant to subscribe to tracks |
| `canUpdateOwnMetadata` | boolean | `false` | Allow participant to update its own metadata |
| `hidden` | boolean | `false` | Hide participant from others in the room |
| `kind` | string | `standard` | [Type of participant](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#types-of-participants) (standard, ingress, egress, sip, agent, or connector). This field is typically set by LiveKit internals. |
| `destinationRoom` | string |  | Name of the room a participant can be [forwarded](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#forwardparticipant) to. |

> 🔥 **Omitted permissions are granted**
> 
> The server evaluates `canPublish`, `canSubscribe`, and `canPublishData` separately, and grants each one that the token leaves out. A token that sets only `canSubscribe: true` still lets the participant publish tracks and data. To deny a permission, set it to `false` explicitly.

#### Creating a subscribe-only token

A subscribe-only token must set both `canPublish` and `canPublishData` to `false`. Setting `canSubscribe: true` alone doesn't deny publishing. If you set only `canPublish: false`, the server also denies data publishing, because `canPublishData` defaults to the value of `canPublish`. Setting `canPublishData: false` explicitly keeps the token subscribe-only if `canPublish` changes later.

The decoded `video` grant of a subscribe-only token looks like this:

```json
{
  ...
  "video": {
    "room": "myroom",
    "roomJoin": true,
    "canSubscribe": true,
    "canPublish": false,
    "canPublishData": false
  }
}

```

The following examples create a subscribe-only token with each server SDK:

**Node.js**:

```typescript
import { AccessToken, VideoGrant } from 'livekit-server-sdk';

const at = new AccessToken('api-key', 'secret-key', {
  identity: 'participant-identity',
});

const videoGrant: VideoGrant = {
  room: 'my-room',
  roomJoin: true,
  canSubscribe: true,
  canPublish: false,
  canPublishData: false,
};

at.addGrant(videoGrant);

const token = await at.toJwt();

```

---

**Python**:

The Python SDK writes `can_publish`, `can_subscribe`, and `can_publish_data` into every token with a default of `True`. Pass `False` to deny them.

```python
from livekit import api
import os

token = api.AccessToken(os.environ['LIVEKIT_API_KEY'],
                        os.environ['LIVEKIT_API_SECRET']) \
    .with_identity("participant-identity") \
    .with_grants(api.VideoGrants(
        room_join=True,
        room="my-room",
        can_subscribe=True,
        can_publish=False,
        can_publish_data=False)).to_jwt()

```

---

**Ruby**:

```ruby
require 'livekit'

token = LiveKit::AccessToken.new(api_key: 'yourkey', api_secret: 'yoursecret')
token.identity = 'participant-identity'

token.video_grant=(LiveKit::VideoGrant.new(roomJoin: true,
                                           room: 'my-room',
                                           canSubscribe: true,
                                           canPublish: false,
                                           canPublishData: false))

puts token.to_jwt

```

---

**Go**:

In the Go SDK, the publish and subscribe fields are pointers, and the server reads a nil pointer as `true`. Use the setter methods to deny them.

```go
import (
  "time"

  "github.com/livekit/protocol/auth"
)

func getSubscribeOnlyToken(apiKey, apiSecret, room, identity string) (string, error) {
  at := auth.NewAccessToken(apiKey, apiSecret)

  videoGrant := &auth.VideoGrant{
    RoomJoin: true,
    Room:     room,
  }
  videoGrant.SetCanSubscribe(true)
  videoGrant.SetCanPublish(false)
  videoGrant.SetCanPublishData(false)

  at.SetVideoGrant(videoGrant).
    SetIdentity(identity).
    SetValidFor(time.Hour)

  return at.ToJWT()
}

```

---

**Kotlin**:

```kotlin
import io.livekit.server.AccessToken
import io.livekit.server.CanPublish
import io.livekit.server.CanPublishData
import io.livekit.server.CanSubscribe
import io.livekit.server.RoomJoin
import io.livekit.server.RoomName

val token = AccessToken(System.getenv("LIVEKIT_API_KEY"), System.getenv("LIVEKIT_API_SECRET"))
token.identity = "participant-identity"

token.addGrants(
    RoomJoin(true),
    RoomName("my-room"),
    CanSubscribe(true),
    CanPublish(false),
    CanPublishData(false),
)

println(token.toJwt())

```

---

**Rust**:

```rust
use livekit_api::access_token;
use std::env;

fn create_subscribe_only_token() -> Result<String, access_token::AccessTokenError> {
    let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
    let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

    access_token::AccessToken::with_api_key(&api_key, &api_secret)
        .with_identity("participant-identity")
        .with_grants(access_token::VideoGrants {
            room_join: true,
            room: "my-room".to_string(),
            can_subscribe: Some(true),
            can_publish: Some(false),
            can_publish_data: Some(false),
            ..Default::default()
        })
        .to_jwt()
}

```

The [LiveKit CLI](https://docs.livekit.io/intro/basics/cli.md) has no flags that deny publishing. A token created with `lk token create --join` can publish and subscribe. To create a subscribe-only token with the CLI, pass the permissions as JSON with the `--grant` flag:

```shell
lk token create --join --room my-room --identity participant-identity \
  --grant '{"canSubscribe":true,"canPublish":false,"canPublishData":false}'

```

#### Creating a camera-only token

This example shows how to create a token where the participant can publish camera tracks, but disallow other sources:

```json
{
  ...
  "video": {
    "room": "myroom",
    "roomJoin": true,
    "canSubscribe": true,
    "canPublish": true,
    "canPublishSources": ["camera"]
  }
}

```

### SIP grant

To interact with the SIP service, permission must be granted in the `sip` field of the JWT.

This field may contain the following properties:

| field | type | description |
| --- | --- | --- |
| `admin` | boolean | Permission to manage SIP trunks and dispatch rules. |
| `call` | boolean | Permission to make SIP calls via `CreateSIPParticipant`. |

#### Creating a token with SIP grants

This example shows how to create a token where the participant can manage SIP trunks and dispatch rules, and make SIP calls:

**Node.js**:

```typescript
import { AccessToken, SIPGrant, VideoGrant } from 'livekit-server-sdk';

const roomName = 'name-of-room';
const participantName = 'user-name';

const at = new AccessToken('api-key', 'secret-key', {
  identity: participantName,
});

const sipGrant: SIPGrant = { 
  admin: true,
  call: true,
};  

const videoGrant: VideoGrant = { 
  room: roomName,
  roomJoin: true,
};  

at.addGrant(sipGrant);
at.addGrant(videoGrant);

const token = await at.toJwt();
console.log('access token', token);

```

---

**Python**:

```python
from livekit import api
import os

token = api.AccessToken(os.environ['LIVEKIT_API_KEY'],
                        os.environ['LIVEKIT_API_SECRET']) \
    .with_identity("identity") \
    .with_name("name") \
    .with_grants(api.VideoGrants(
        room_join=True,
        room="my-room")) \
    .with_sip_grants(api.SIPGrants(
        admin=True,
        call=True)).to_jwt()

```

---

**Ruby**:

```ruby
require 'livekit'

token = LiveKit::AccessToken.new(api_key: 'yourkey', api_secret: 'yoursecret')
token.identity = 'participant-identity'
token.name = 'participant-name'

token.video_grant=(LiveKit::VideoGrant.from_hash(roomJoin: true,
                                                 room: 'room-name'))
token.sip_grant=(LiveKit::SIPGrant.from_hash(admin: true, call: true))

puts token.to_jwt

```

---

**Go**:

```go
import (
  "time"

  "github.com/livekit/protocol/auth"
)

func getJoinToken(apiKey, apiSecret, room, identity string) (string, error) {

  at := auth.NewAccessToken(apiKey, apiSecret)

  videoGrant := &auth.VideoGrant{
    RoomJoin:     true,
    Room:         room,
  }

  sipGrant := &auth.SIPGrant{
    Admin:     true,
    Call:      true,
  }

  at.SetSIPGrant(sipGrant).
    SetVideoGrant(videoGrant).
    SetIdentity(identity).
    SetValidFor(time.Hour)

  return at.ToJWT()
}

```

---

**Kotlin**:

```kotlin
import io.livekit.server.AccessToken
import io.livekit.server.RoomJoin
import io.livekit.server.RoomName
import io.livekit.server.SIPAdmin
import io.livekit.server.SIPCall

val token = AccessToken(System.getenv("LIVEKIT_API_KEY"), System.getenv("LIVEKIT_API_SECRET"))
token.identity = "participant-identity"
token.name = "participant-name"

token.addGrants(RoomJoin(true), RoomName("room-name"))
token.addSIPGrants(SIPAdmin(true), SIPCall(true))

println(token.toJwt())

```

---

**Rust**:

```rust
use livekit_api::access_token;
use std::env;

fn create_token() -> Result<String, access_token::AccessTokenError> {
    let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
    let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

    let token = access_token::AccessToken::with_api_key(&api_key, &api_secret)
        .with_identity("rust-bot")
        .with_name("Rust Bot")
        .with_grants(access_token::VideoGrants {
             room_join: true,
             room: "my-room".to_string(),
             ..Default::default()
        })
        .with_sip_grants(access_token::SIPGrants {
            admin: true,
            call: true
        })
        .to_jwt();
    return token
}

```

### Room configuration

You can create an access token for a user that includes room configuration options. The configuration is applied only when the room is first created. If the room already exists, LiveKit ignores the configuration in the token. This is useful for [explicitly dispatching an agent](https://docs.livekit.io/agents/server/agent-dispatch.md) when the room is created.

For the full list of `RoomConfiguration` fields, see [RoomConfiguration](https://docs.livekit.io/reference/server/server-apis.md#roomconfiguration).

#### Creating a token with room configuration

**Node.js**:

For a full example of explicit agent dispatch, see the [example](https://github.com/livekit/node-sdks/blob/main/examples/agent-dispatch/index.ts) in GitHub.

```typescript
import { AccessToken, VideoGrant } from 'livekit-server-sdk';
import { RoomAgentDispatch, RoomConfiguration } from '@livekit/protocol';

const roomName = 'name-of-room';
const participantName = 'user-name';
const agentName = 'my-agent';

const at = new AccessToken('api-key', 'secret-key', {
  identity: participantName,
});

const videoGrant: VideoGrant = { 
  room: roomName,
  roomJoin: true,
};  

at.addGrant(videoGrant);
at.roomConfig = new RoomConfiguration({
  agents: [
    new RoomAgentDispatch({
      agentName,
      metadata: "test-metadata",
      // deployment: "staging", // Optional; empty = production
    })
  ]
});

const token = await at.toJwt();
console.log('access token', token);

```

---

**Python**:

For a full example of explicit agent dispatch, see the [example](https://github.com/livekit/python-sdks/blob/main/examples/agent_dispatch.py) in GitHub.

```python
from livekit import api
import os

token = api.AccessToken(os.environ['LIVEKIT_API_KEY'],
                        os.environ['LIVEKIT_API_SECRET']) \
    .with_identity("identity") \
    .with_name("name") \
    .with_grants(api.VideoGrants(
        room_join=True,
        room="my-room")) \
        .with_room_config(
            api.RoomConfiguration(
                agents=[
                    api.RoomAgentDispatch(
                        agent_name="my-agent", metadata="test-metadata"
                    )
                ],
            ),
        ).to_jwt()

```

---

**Ruby**:

```ruby
require 'livekit'

token = LiveKit::AccessToken.new(api_key: 'yourkey', api_secret: 'yoursecret')
token.identity = 'participant-identity'
token.name = 'participant-name'

token.video_grant=(LiveKit::VideoGrant.new(roomJoin: true,
                                           room: 'room-name'))
token.room_config=(LiveKit::Proto::RoomConfiguration.new(
    max_participants: 10,
    agents: [LiveKit::Proto::RoomAgentDispatch.new(
      agent_name: "my-agent",
      metadata: "test-metadata",
    )]
  )
)

puts token.to_jwt

```

---

**Go**:

```go
import (
  "time"

  "github.com/livekit/protocol/auth"
  "github.com/livekit/protocol/livekit"
)

func getJoinToken(apiKey, apiSecret, room, identity string) (string, error) {

  at := auth.NewAccessToken(apiKey, apiSecret)

  videoGrant := &auth.VideoGrant{
    RoomJoin:     true,
    Room:         room,
  }

  roomConfig := &livekit.RoomConfiguration{
    Agents: []*livekit.RoomAgentDispatch{{
      AgentName: "my-agent",
      Metadata:  "test-metadata",
      // Deployment: "staging", // Optional; empty = production
    }},
  }

  at.SetVideoGrant(videoGrant).
    SetRoomConfig(roomConfig).
    SetIdentity(identity).
    SetValidFor(time.Hour)

  return at.ToJWT()
}

```

---

**Kotlin**:

```kotlin
import io.livekit.server.AccessToken
import io.livekit.server.RoomJoin
import io.livekit.server.RoomName
import livekit.LivekitAgentDispatch
import livekit.LivekitRoom.RoomConfiguration

val token = AccessToken(System.getenv("LIVEKIT_API_KEY"), System.getenv("LIVEKIT_API_SECRET"))
token.identity = "participant-identity"
token.name = "participant-name"

token.addGrants(RoomJoin(true), RoomName("room-name"))

token.roomConfiguration = with(RoomConfiguration.newBuilder()) {
    maxParticipants = 10
    addAgents(
        LivekitAgentDispatch.RoomAgentDispatch.newBuilder()
            .setAgentName("my-agent")
            .setMetadata("test-metadata")
            .build()
    )
    build()
}

println(token.toJwt())

```

---

**Rust**:

```rust
use livekit_api::access_token;
use livekit_protocol::{RoomAgentDispatch, RoomConfiguration};
use std::env;

fn create_token() -> Result<String, access_token::AccessTokenError> {
    let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
    let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

    let token = access_token::AccessToken::with_api_key(&api_key, &api_secret)
        .with_identity("rust-bot")
        .with_name("Rust Bot")
        .with_grants(access_token::VideoGrants {
             room_join: true,
             room: "my-room".to_string(),
             ..Default::default()
        })
        .with_room_config(RoomConfiguration {
            agents: vec![RoomAgentDispatch {
                agent_name: "my-agent".to_string(),
                metadata: "test-metadata".to_string(),
                // deployment: "staging".to_string(), // Optional; empty = production
                ..Default::default()
            }],
            ..Default::default()
        })
        .to_jwt();
    return token
}

```

## Token lifecycle

Tokens have a lifecycle that includes refresh and permission updates during a session.

### Token refresh

LiveKit server proactively issues refreshed tokens to connected clients, ensuring they can reconnect if disconnected. Refreshed tokens expire after 10 minutes or the remaining lifetime of the original token, whichever is longer. This lets clients with long-lived tokens reconnect successfully after extended network drops.

Tokens are also automatically refreshed when there are changes to a participant's name, permissions, or metadata.

### Token revocation

When a participant's permissions are updated or they are removed from a room, their existing token is automatically revoked. This prevents the participant from using an old, cached token to reconnect with outdated permissions.

> ℹ️ **Cloud-only feature**
> 
> Token revocation is only available on LiveKit Cloud. For [self-hosted deployments](#self-hosted), see the following section.

Token revocation works by tracking the token's not-before (`nbf`) timestamp. When permissions change or a participant is removed, the server sets a revocation cutoff and rejects reconnections from tokens whose `nbf` is earlier than it. By default, the cutoff is the server's current time, with a one-minute buffer to allow for clock differences.

This security feature ensures:

- Removed participants can't rejoin with their existing token while the revocation is in effect.
- Permission revocations take effect immediately, even for reconnections.
- Participants must request a new token to reconnect.

Because revocation is evaluated per token against its `nbf` value, and LiveKit [refreshes tokens](#token-refresh) automatically during a session, a participant can hold a refreshed token whose `nbf` is more recent than the one you revoked. With the default one-minute buffer, a token issued within about a minute of the removal still passes the check, so the participant can rejoin until that token expires. To reject a rejoin strictly, pass an explicit `revoke_token_ts` when you call `RemoveParticipant`.

You can also revoke the token of a participant who has already left the room by calling `RemoveParticipant` with their identity. By default, the API returns a `participant does not exist` error, but the token is still revoked. Pass `revoke_token_ts` to set the revocation cutoff to a specific moment (for example, an event in your own app's timeline) and receive a successful response instead.

On LiveKit Cloud, a revocation stays in effect for 10 minutes after the `RemoveParticipant` or `UpdateParticipant` call. After that, LiveKit accepts the revoked token again if it hasn't expired. Tokens issued without an explicit time-to-live (TTL) default to 6 hours in most server SDKs (10 minutes in Ruby), so to make sure a removed participant can't rejoin, issue tokens with a TTL of 10 minutes or less, for example `ttl: '10m'` in Node.js or `SetValidFor(10 * time.Minute)` in Go. A short TTL doesn't disconnect participants who are already connected. LiveKit refreshes their tokens every 5 minutes.

To learn more, see [Remove participant](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#removeparticipant) and [Setting an explicit revocation cutoff](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#removeparticipant-revoke-token-ts).

#### Self-hosted deployments

For self-hosted deployments, removing a participant or updating their permissions doesn't invalidate the participant's existing token. To prevent a participant from rejoining the same room or using a token with outdated permissions, generate access tokens with a short Time-To-Live (TTL).

When you remove a participant, do not generate a new token for the same participant via your application's backend.

### Updating permissions

A participant's permissions can be updated at any time, even after they've already connected. This is useful in applications where the participant's role could change during the session, such as in a participatory livestream.

It's possible to issue a token with `canPublish: false` initially, and then update it to `canPublish: true` during the session. Permissions can be changed with the [`UpdateParticipant`](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#updating-participant-permissions) server API.

---

## Test & Evaluate

### Get Started

---

## Introduction

## Overview

LiveKit provides tools to test agents during development, verify behavior on every change, and observe real sessions in production. This section covers Agent Console for interactive debugging, unit tests and Agent Simulations for automated checks, Agent Evals for scoring production sessions against your rules, and agent observability for sessions with real users.

These tools cover different levels of a conversation and give you different levels of control. Turn-level assertions catch specific regressions. Whole-conversation runs evaluated by an LLM judge catch behavior that emerges across multiple turns. Production observability reveals behavior that isn't covered by tests.

## The testing lifecycle

Each stage catches a different class of problems, from issues you find while developing to behavior that only appears in production.

| Stage | Tool | Who drives the conversation | Where it runs |
| --- | --- | --- | --- |
| While you build | [Agent Console](https://docs.livekit.io/testing/agent-console.md) | You, by voice or by typing. | The dashboard, against a local or deployed agent. |
| On every commit | [Unit tests](https://docs.livekit.io/testing/unit-tests.md) | Scripted input and assertions you define. | Your test suite, locally or in CI. |
| On every pull request | [Agent Simulations](https://docs.livekit.io/testing/simulations.md) | An LLM-driven user pursuing a goal, graded by a judge. | LiveKit Cloud, in parallel. Use text runs on every pull request, and save audio runs for a nightly or pre-release pass. |
| In production | [Agent Evals](https://docs.livekit.io/testing/evals.md) and [agent insights](https://docs.livekit.io/testing/observability/insights.md) | Real users. | LiveKit Cloud. Evals score every session against your rules and group failures into patterns. |

To speak to a local agent from your terminal instead of the dashboard, use [console mode](https://docs.livekit.io/agents/server/startup-modes.md#console-mode) in the LiveKit CLI.

## Observing agents in production

Tests verify how an agent handles the cases you define. Observability shows what happens in real sessions, including cases your tests don't cover. LiveKit Cloud records each session as a transcript, a trace, and a set of metrics. You can inspect this data in the dashboard, collect it in your own systems, or export it to a third-party backend.

Observability focuses on the conversation: what the agent said, whether a tool call succeeded, and how the session performed. For information about the service running the conversation, such as whether a process crashed or whether logs reach your monitoring provider, see the [Logs](https://docs.livekit.io/deploy/agents/logs.md) and [Log drains](https://docs.livekit.io/deploy/agents/log-drains.md) topics in **Manage & Deploy**.

## Third-party testing tools

First-party testing covers text and audio conversations against your own agent. For broader evaluation suites, load testing, or production monitoring beyond what LiveKit provides, consider these third-party services:

- **[Bluejay](https://getbluejay.ai/)**: End-to-end testing for voice agents powered by real-world simulations.

- **[Braintrust](https://www.braintrust.dev/)**: Turn production calls into evals to test changes to your voice agent.

- **[Cekura](https://www.cekura.ai/)**: Testing and monitoring for voice AI agents.

- **[Coval](https://www.coval.dev/)**: Manage your AI conversational agents. Simulation & evaluations for voice and chat agents.

- **[Hamming](https://hamming.ai/)**: At-scale testing & production monitoring for AI voice agents.

## In this section

- **[Debugging and testing](https://docs.livekit.io/testing/overview.md)**: Choose between Agent Console, the debugger, and unit tests.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: Debug a running agent in realtime, and watch live sessions as a hidden participant.

- **[Agent Simulations](https://docs.livekit.io/testing/simulations.md)**: Run your agent end to end against a simulated user and grade the whole conversation.

- **[Agent Evals](https://docs.livekit.io/testing/evals.md)**: Score production sessions against your rules, and find the patterns behind failures.

- **[Unit tests](https://docs.livekit.io/testing/unit-tests.md)**: Assert on messages, tool calls, and handoffs turn by turn, in pytest or Vitest.

- **[Observability](https://docs.livekit.io/testing/observability.md)**: Inspect transcripts, traces, and metrics for every session.

---

### Debugging and testing

---

## Debugging and testing overview

## Overview

Building a voice agent involves more than writing the agent logic. You need to interact with it while you develop, investigate unexpected behavior, and verify that changes don't introduce regressions. The tools in this section support these tasks without requiring a live user session.

Agent Console provides an interactive way to talk to a running agent and inspect its behavior. The CLI debugger lets you reproduce conversations, in text or speech, from a script or coding agent. Unit tests let you turn specific behaviors into repeatable tests that run locally or in CI.

The tools complement each other. Use Agent Console and the CLI debugger to explore agent behavior, then add the cases worth testing to your unit tests so they run with your test suite.

Together, these tools cover the development and testing loop, from exploring an agent during development to verifying behavior as the code changes. For more realistic, multi-turn evaluation with a simulated user, see [Agent Simulations](https://docs.livekit.io/testing/simulations.md). To investigate behavior from sessions with real users, see [agent observability](https://docs.livekit.io/testing/observability.md).

## Choosing a tool

All three tools run without a LiveKit room. They differ in how the conversation is driven and where the agent runs.

| Tool | Who drives the conversation | Where it runs |
| --- | --- | --- |
| [Agent Console](https://docs.livekit.io/testing/agent-console.md) | You, by voice or by typing. | The browser, against a local or deployed agent. |
| [CLI Agent Debugger](https://docs.livekit.io/testing/debugger.md) | A script or coding agent, one command at a time. | Your machine, in text mode. |
| [Unit tests](https://docs.livekit.io/testing/unit-tests.md) | Scripted input and assertions you define. | Your test suite, locally or in CI. |

## What to test

Test your agent in the following areas:

- **Expected behavior**: Does your agent respond with the expected intent and tone for common use cases?
- **Tool usage**: Are tools called with the expected arguments and context?
- **Error handling**: How does your agent respond to invalid input or tool failures?
- **Grounding**: Does your agent stay factual and avoid hallucinating information?
- **Misuse resistance**: How does your agent respond to attempts to misuse or manipulate it?

Use unit tests for turn-level behaviors such as tool usage and error handling. Use Agent Simulations for behaviors that span multiple turns, such as conversation flow, memory, and misuse resistance.

> 💡 **Text-first testing**
> 
> Unit tests run in text mode, using an LLM through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) or a model plugin. Simulations communicate with your agent using text by default, and can also run over [audio](https://docs.livekit.io/testing/simulations.md#audio-simulations) to exercise the full STT-LLM-TTS pipeline.
> 
> Text mode is a cost-efficient and deterministic way to test agent behavior. Use it while you iterate, and reserve audio runs for turn-taking and speech-specific issues.

## In this section

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: Debug a running agent in realtime and watch live sessions in the browser.

- **[CLI Agent Debugger](https://docs.livekit.io/testing/debugger.md)**: Drive a text conversation with a local agent from a script or coding agent.

- **[Unit tests](https://docs.livekit.io/testing/unit-tests.md)**: Assert on messages, tool calls, and handoffs turn by turn, in pytest or Vitest.
