
## Room management

## Overview

A `Room` represents a LiveKit session. Apps such as AI agents, web clients, and mobile clients join a room as participants. Participants can publish audio, video, and data to the room. To set a participant limit for a room, use [`max_participants`](https://docs.livekit.io/reference/other/roomservice-api.md#createroom). Agent and egress participants don't count toward this limit. All other participants do, including SIP participants. When the room is full, the server refuses new joins. On LiveKit Cloud, [participant concurrency limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md#concurrency-limits) also apply across rooms.

Each participant in a room receives updates about changes to other participants in the same room. For example, when a participant adds, removes, or modifies the state (for example, mute) of a track, other participants are notified of this change. This is a powerful mechanism for synchronizing state and fundamental to building any realtime experience.

A room can be created manually via [server API](https://docs.livekit.io/intro/basics/rooms-participants-tracks/rooms.md#create-a-room), or automatically, when the first participant joins it. Once the last participant leaves a room, it closes after a short delay.

### Automatic room creation

Automatic room creation is on by default. When it's on, joining a room that doesn't exist creates it, as does [dispatching an agent](https://docs.livekit.io/agents/server/agent-dispatch.md#via-api) to it. This includes a room that already closed. A participant that joins late, such as an agent that joins after the caller hangs up, creates the room again.

You can turn automatic room creation off:

- In LiveKit Cloud, clear **Automatically create rooms on participant join** in the project settings. Participants can then join only rooms that already exist. Create each room with [`CreateRoom`](#create-a-room) before anyone joins.
- In a self-hosted deployment, set `auto_create: false` under `room` in your server config. A participant whose token has the `roomCreate` grant can still create a room by joining it.

## Initialize LiveKitAPI

Room management is handled through the `room` service on `LiveKitAPI`, the single entry point to every LiveKit server API. Create it with your API key and secret, or a pre-signed [access token](https://docs.livekit.io/frontends/build/authentication/custom.md) for client-side use where the API secret must not be exposed. In most cases, when omitted, the host and credentials fall back to the `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, and `LIVEKIT_TOKEN` environment variables. Fallback support varies by SDK, so see the tab for your language.

**Node.js**:

```typescript
import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI({
  host: 'https://my.livekit.host',
  apiKey: 'api-key',
  secret: 'secret',
});

```

---

**Python**:

```shell
uv add livekit-api

```

```python
from livekit import api

# Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment.
async with api.LiveKitAPI() as lkapi:
    ...  # use lkapi.room, lkapi.sip, etc.

```

---

**Ruby**:

```ruby
require 'livekit'

lkapi = LiveKit::LiveKitAPI.new('https://my.livekit.host',
                                api_key: 'api-key', api_secret: 'secret')

```

---

**Go**:

```go
import (
  lksdk "github.com/livekit/server-sdk-go/v2"
  "github.com/livekit/protocol/livekit"
)

api, err := lksdk.NewLiveKitAPI(lksdk.WithURL("https://my.livekit.host"),
  lksdk.WithAPIKey("api-key", "secret"))

```

---

**Kotlin**:

```kotlin
import io.livekit.server.LiveKitAPI

// createClient reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from
// the environment when omitted. For a pre-signed token (LIVEKIT_TOKEN), use
// LiveKitAPI.createClientWithToken instead.
val api = LiveKitAPI.createClient("https://my.livekit.host", "api-key", "secret")

```

---

**Rust**:

```rust
use livekit_api::services::LiveKitApi;

// The Rust SDK reads only LIVEKIT_API_KEY and LIVEKIT_API_SECRET from the
// environment (via LiveKitApi::new). The host is always explicit, and there's
// no LIVEKIT_TOKEN fallback.
let api = LiveKitApi::with_api_key("https://my.livekit.host", "api-key", "secret");

```

## Create a room

**LiveKit CLI**:

```shell
lk room create --empty-timeout 600 myroom

```

---

**Node.js**:

```typescript
const room = await api.room.createRoom({
  name: 'myroom',
  emptyTimeout: 10 * 60, // 10 minutes
  maxParticipants: 20,
});

```

---

**Python**:

```python
from livekit.api import CreateRoomRequest

room = await lkapi.room.create_room(CreateRoomRequest(
  name="myroom",
  empty_timeout=10 * 60,
  max_participants=20,
))

```

---

**Ruby**:

```ruby
room = lkapi.room.create_room('myroom', empty_timeout: 10 * 60, max_participants: 20)

```

---

**Go**:

```go
room, err := api.Room().CreateRoom(context.Background(), &livekit.CreateRoomRequest{
  Name:            "myroom",
  EmptyTimeout:    10 * 60, // 10 minutes
  MaxParticipants: 20,
})

```

---

**Kotlin**:

```kotlin
val room = api.room.createRoom(
    name = "myroom",
    emptyTimeout = 10 * 60, // 10 minutes
    maxParticipants = 20,
).execute().body()

```

---

**Rust**:

```rust
use livekit_api::services::room::CreateRoomOptions;

let room = api.room().create_room("myroom", CreateRoomOptions {
    empty_timeout: 10 * 60, // 10 minutes
    max_participants: 20,
    ..Default::default()
}).await?;

```

## List rooms

**LiveKit CLI**:

```shell
lk room list

```

---

**Node.js**:

```typescript
const rooms = await api.room.listRooms();

```

---

**Python**:

```python
from livekit.api import ListRoomsRequest

rooms = await lkapi.room.list_rooms(ListRoomsRequest())

```

---

**Ruby**:

```ruby
rooms = lkapi.room.list_rooms

```

---

**Go**:

```go
rooms, err := api.Room().ListRooms(context.Background(), &livekit.ListRoomsRequest{})

```

---

**Kotlin**:

```kotlin
val rooms = api.room.listRooms().execute().body()

```

---

**Rust**:

```rust
let rooms = api.room().list_rooms(vec![]).await?;

```

## Delete a room

Deleting a room causes all Participants to be disconnected.

**LiveKit CLI**:

```shell
lk room delete myroom

```

---

**Node.js**:

```typescript
await api.room.deleteRoom('myroom');

```

---

**Python**:

```python
from livekit.api import DeleteRoomRequest

await lkapi.room.delete_room(DeleteRoomRequest(room="myroom"))

```

---

**Ruby**:

```ruby
lkapi.room.delete_room(room: 'myroom')

```

---

**Go**:

```go
_, err := api.Room().DeleteRoom(context.Background(), &livekit.DeleteRoomRequest{
  Room: "myroom",
})

```

---

**Kotlin**:

```kotlin
api.room.deleteRoom("myroom").execute()

```

---

**Rust**:

```rust
api.room().delete_room("myroom").await?;

```

## Handling errors

A failed server API call surfaces a `ServerError` carrying the error code, message, and any server-provided metadata. In Node.js, Python, and Ruby it's thrown; in Go, Kotlin, and Rust it's returned (Kotlin decodes it from the response).

**Node.js**:

```typescript
import { ServerError } from 'livekit-server-sdk';

try {
  await api.room.createRoom({ name: 'myroom' });
} catch (e) {
  if (e instanceof ServerError) {
    console.error(e.code, e.message);
  }
}

```

---

**Python**:

```python
from livekit import api

try:
    await lkapi.room.create_room(api.CreateRoomRequest(name="myroom"))
except api.ServerError as e:
    print(e.code, e.message)

```

---

**Ruby**:

```ruby
begin
  lkapi.room.create_room('myroom')
rescue LiveKit::ServerError => e
  puts "#{e.code}: #{e.message}"
end

```

---

**Go**:

```go
import "errors"

_, err := api.Room().CreateRoom(context.Background(), &livekit.CreateRoomRequest{Name: "myroom"})
var serverErr lksdk.ServerError
if errors.As(err, &serverErr) {
  fmt.Println(serverErr.Code(), serverErr.Msg())
}

```

---

**Kotlin**:

```kotlin
import io.livekit.server.ServerError

val response = api.room.createRoom(name = "myroom").execute()
if (!response.isSuccessful) {
    val error = ServerError.from(response)
    println("${error?.code}: ${error?.message}")
}

```

---

**Rust**:

```rust
if let Err(e) = api.room().create_room("myroom", Default::default()).await {
    eprintln!("create_room failed: {e}");
}

```
