
## Track egress

## Overview

Track egress is the simplest way to export individual tracks to cloud storage or a server via WebSocket.

> ℹ️ **One audio or video track**
> 
> Track egress exports one track, either video or audio. If you want to export video and audio together, use [TrackComposite egress](https://docs.livekit.io/transport/media/ingress-egress/egress/participant.md).

> 🔥 **Server-side subscription management**
> 
> If you use a server-side subscription manager, calling `UpdateSubscriptions` against the egress participant overrides the track that egress subscribed to and causes the recording to capture the wrong track. For details, see [Server-side subscription management](https://docs.livekit.io/transport/media/ingress-egress/egress.md#server-side-subscription-management).

Egress exports video tracks as is, without transcoding. Audio tracks are always decoded and re-encoded as stereo Opus, so a mono source produces a two-channel file. Egress picks the container based on the track codec:

- H.264: MP4
- VP8 and VP9: WebM
- Opus, PCMU, and PCMA: OGG

- **[Export to Azure Blob Storage](https://docs.livekit.io/reference/other/egress/examples.md#exporting-individual-video-tracks-without-transcoding)**: See an example of exporting individual video tracks to Azure Blob Storage without transcoding.

## Stream audio to WebSocket

You can add custom stream processing by starting a TrackEgress to your WebSocket server. This will give you a realtime streaming export of your audio tracks. (WebSocket streaming is only available for audio tracks).

The tracks will be exported as raw PCM data. This format is compatible with most transcription services.

- Format: `pcm_s16le`
- Content type: `audio/x-raw`
- Sample rate: matches incoming, typically 48kHz

When a `TrackEgressRequest` is started with a WebSocket URL, we'll initiate a WebSocket session to the designated URL. We recommend using query parameters in the URL in order to help you identify the track. For example: `wss://your-server.com/egress?trackID=<trackID>&participant=<participantIdentity>`

We'll send a combination of binary and text frames. Binary frames would contain audio data. Text frames will contain end user events on the tracks. For example: if the track was muted, you will receive the following:

```json
{ "muted": true }

```

And when unmuted:

```json
{ "muted": false }

```

The WebSocket connection will terminate when the track is unpublished (or if the participant leaves the room).

**LiveKit CLI**:

```json
{
  "room_name": "my-room",
  "track_id": "TR_XXXXXXXXXXXX",
  "websocket_url": "wss://my-websocket-server.com"
}

```

```shell
lk egress start --type track request.json

```

```shell
Egress started. Egress ID: EG_XXXXXXXXXXXX

```

---

**Node.js**:

```typescript
import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.startTrackEgress('my-room', 'wss://my-websocket-server.com', trackID);
const egressID = info.egressId;

```

---

**Python**:

```python
from livekit import api

async with api.LiveKitAPI() as lkapi:
    info = await lkapi.egress.start_track_egress(
        api.TrackEgressRequest(
            room_name="my-room",
            track_id="TR_XXXXXXXXXXXX",
            websocket_url="wss://my-websocket-server.com",
        )
    )
    egress_id = info.egress_id

```

---

**Ruby**:

```ruby
require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
info = lkapi.egress.start_track_egress(
  'my-room',
  'wss://my-websocket-server.com',
  'TR_XXXXXXXXXXXX',
)
puts info

```

---

**Go**:

```go
api, err := lksdk.NewLiveKitAPI()
if err != nil {
  panic(err)
}

trackRequest := &livekit.TrackEgressRequest{
  RoomName: "my-room",
  TrackId:  "TR_XXXXXXXXXXXX",
  Output: &livekit.TrackEgressRequest_WebsocketUrl{
    WebsocketUrl: "wss://my-websocket-server.com",
  },
}

info, err := api.Egress().StartTrackEgress(ctx, trackRequest)
egressID := info.EgressId

```

---

**Kotlin**:

```kotlin
import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient()
val info = api.egress.startTrackEgress(
    "my-room",
    "wss://my-websocket-server.com",
    "TR_XXXXXXXXXXXX",
).execute().body()
val egressId = info?.egressId

```

---

**Rust**:

```rust
use livekit_api::services::egress::{EgressClient, TrackEgressOutput};
use livekit_api::services::LiveKitApi;

let api = LiveKitApi::new("https://my-livekit-host")?;
let info = api
    .egress()
    .start_track_egress(
        "my-room",
        TrackEgressOutput::WebSocket("wss://my-websocket-server.com".to_string()),
        "TR_XXXXXXXXXXXX",
    )
    .await?;
let egress_id = info.egress_id;

```
