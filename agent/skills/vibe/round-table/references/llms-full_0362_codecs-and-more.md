
## Codecs and more

## Video codec support

LiveKit supports multiple video codecs to suit different application needs:

- H.264
- VP8
- VP9 (including SVC)
- AV1 (including SVC)

Scalable Video Coding (SVC) is a feature of newer codecs like VP9 and AV1 that provides the following benefits:

- Improves bitrate efficiency by letting higher quality layers leverage information from lower quality layers.
- Enables instant layer switching without waiting for keyframes.
- Incorporates multiple spatial (resolution) and temporal (frame rate) layers in a single stream.

When using VP9 or AV1, SVC is automatically activated with L3T3_KEY `scalabilityMode` (three spatial and temporal layers).

You can specify which codec to use when connecting to a room. To learn more, see the examples in the following sections.

## Video quality presets

LiveKit provides preset resolutions when creating video tracks. These presets include common resolutions and aspect ratios:

- h720 (1280x720)
- h540 (960x540)
- h360 (640x360)
- h180 (320x180)

The presets also include recommended bitrates and framerates for optimal quality. You can use these presets or define custom parameters based on your needs.

**React**:

```js
const localParticipant = useLocalParticipant();

const audioTrack = await createLocalAudioTrack();
const audioPublication = await localParticipant.publishTrack(audioTrack, {
  red: false,
});

```

---

**JavaScript**:

```js
const audioTrack = await createLocalAudioTrack();
const audioPublication = await room.localParticipant.publishTrack(audioTrack, {
  red: false,
});

```

---

**C++**:

```cpp
auto source = std::make_shared<livekit::AudioSource>(48000, 1);
auto audio_track = livekit::LocalAudioTrack::createLocalAudioTrack("audio", source);

livekit::TrackPublishOptions options;
options.source = livekit::TrackSource::SOURCE_MICROPHONE;
options.red = false;

if (auto lp = room->localParticipant().lock()) {
  lp->publishTrack(audio_track, options);
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

```

## Video track configuration

LiveKit provides extensive control over video track settings through two categories:

- Capture settings: Device selection and capabilities (resolution, framerate, facing mode).
- Publish settings: Encoding parameters (bitrate, framerate, simulcast layers).

Here's how to configure these settings:

**JavaScript**:

```typescript
// Room defaults
const room = new Room({
  videoCaptureDefaults: {
    deviceId: '',
    facingMode: 'user',
    resolution: {
      width: 1280,
      height: 720,
      frameRate: 30,
    },
  },
  publishDefaults: {
    videoEncoding: {
      maxBitrate: 1_500_000,
      maxFramerate: 30,
    },
    videoSimulcastLayers: [
      {
        width: 640,
        height: 360,
        encoding: {
          maxBitrate: 500_000,
          maxFramerate: 20,
        },
      },
      {
        width: 320,
        height: 180,
        encoding: {
          maxBitrate: 150_000,
          maxFramerate: 15,
        },
      },
    ],
  },
});

// Individual track settings
const videoTrack = await createLocalVideoTrack({
  facingMode: 'user',
  resolution: VideoPresets.h720,
});
const publication = await room.localParticipant.publishTrack(videoTrack);

```

---

**Swift**:

```swift
// Room defaults
var room = Room(
  delegate: self,
  roomOptions: RoomOptions(
    defaultCameraCaptureOptions: CameraCaptureOptions(
      position: .front,
      dimensions: .h720_169,
      fps: 30,
    ),
    defaultVideoPublishOptions: VideoPublishOptions(
      encoding: VideoEncoding(
        maxBitrate: 1_500_000,
        maxFps: 30,
      ),
      simulcastLayers: [
        VideoParameters.presetH180_169,
        VideoParameters.presetH360_169,
      ]
    ),
  )
)

// Individual track
let videoTrack = try LocalVideoTrack.createCameraTrack(options: CameraCaptureOptions(
  position: .front,
  dimensions: .h720_169,
  fps: 30,
))
let publication = localParticipant.publishVideoTrack(track: videoTrack)

```

---

**Rust**:

```rust
let source = NativeVideoSource::new(VideoResolution { width: 1280, height: 720 }, false);
let track = LocalVideoTrack::create_video_track("camera", RtcVideoSource::Native(source));

let options = TrackPublishOptions {
    video_encoding: VideoEncoding { max_bitrate: 1_500_000, max_framerate: 30.0 }.into(),
    simulcast_layers: vec![video::H180, video::H360].into(),
    source: TrackSource::Camera,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Video(track), options)
    .await?;

```

## Video simulcast

Simulcast enables publishing multiple versions of the same video track with different bitrate profiles. This allows LiveKit to dynamically forward the most suitable stream based on each recipient's bandwidth and preferred resolution.

LiveKit will automatically select appropriate layers when it detects bandwidth constraints, upgrading to higher resolutions as conditions improve.

Simulcast is enabled by default in all LiveKit SDKs and can be disabled in publish settings if needed.

## Dynacast

Dynamic broadcasting (Dynacast) automatically pauses video layer publications when they aren't being consumed by subscribers. For simulcasted video, if subscribers only use medium and low-resolution layers, the high-resolution publication is paused.

To enable this bandwidth optimization:

**JavaScript**:

```typescript
const room = new Room({
  dynacast: true
});

```

---

**Swift**:

```swift
let room = Room(
  delegate: self,
  roomOptions: RoomOptions(
    dynacast: true
  )
)

```

---

**Rust**:

```rust
let mut options = RoomOptions::default();
options.dynacast = true;

let (room, room_events) = Room::connect(url, token, options).await?;

```

---

**Android**:

```kotlin
val options = RoomOptions(
  dynacast = true
)
var room = LiveKit.create(
  options = options
)

```

---

**Flutter**:

```dart
var room = Room(
  roomOptions: RoomOptions(
    dynacast: true
  ),
)

```

---

**C++**:

```cpp
livekit::RoomOptions options;
options.dynacast = true;

livekit::Room room;
room.connect(ws_url, token, options);

```

With SVC codecs (VP9 and AV1), Dynacast can only pause entire streams, not individual layers, due to SVC encoding characteristics.

## Hi-fi audio

For high-quality audio streaming, LiveKit provides several configuration options to optimize audio quality.

#### Recommended hi-fi settings

For high-quality audio, we provide a preset with our recommended settings:

**React**:

```js
const localParticipant = useLocalParticipant();

const audioTrack = await createLocalAudioTrack({
  channelCount: 2,
  echoCancellation: false,
  noiseSuppression: false,
});
const audioPublication = await localParticipant.publishTrack(audioTrack, {
  audioPreset: AudioPresets.musicHighQualityStereo,
  dtx: false,
  red: false,
});

```

---

**JavaScript**:

```js
const audioTrack = await createLocalAudioTrack({
  channelCount: 2,
  echoCancellation: false,
  noiseSuppression: false,
});

const audioPublication = await room.localParticipant.publishTrack(audioTrack, {
  audioPreset: AudioPresets.musicHighQualityStereo,
  dtx: false,
  red: false,
});

```

---

**Rust**:

```rust
let source = NativeAudioSource::new(AudioSourceOptions::default(), 48_000, 2, 1000);
let track = LocalAudioTrack::create_audio_track("microphone", RtcAudioSource::Native(source));

let options = TrackPublishOptions {
    audio_encoding: audio::MUSIC_HIGH_QUALITY_STEREO.encoding.clone().into(),
    dtx: false,
    red: false,
    source: TrackSource::Microphone,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Audio(track), options)
    .await?;

```

#### Maximum quality settings

LiveKit supports audio tracks up to 510kbps stereo - the highest theoretical quality possible. Note that the listener's playback stack may resample the audio, so actual playback quality may be lower than published quality. For comparison, 256kbps AAC-encoded audio is considered high quality for music streaming services like Spotify.

**React**:

```js
const localParticipant = useLocalParticipant();

const audioTrack = await createLocalAudioTrack({
  channelCount: 2,
  echoCancellation: false,
  noiseSuppression: false,
});
const audioPublication = await localParticipant.publishTrack(audioTrack, {
  audioBitrate: 510000,
  dtx: false,
  red: false,
});

```

---

**JavaScript**:

```js
const audioTrack = await createLocalAudioTrack({
  channelCount: 2,
  echoCancellation: false,
  noiseSuppression: false,
});

const audioPublication = await room.localParticipant.publishTrack(audioTrack, {
  audioBitrate: 510000,
  dtx: false,
  red: false,
});

```

---

**Rust**:

```rust
let source = NativeAudioSource::new(AudioSourceOptions::default(), 48_000, 2, 1000);
let track = LocalAudioTrack::create_audio_track("microphone", RtcAudioSource::Native(source));

let options = TrackPublishOptions {
    audio_encoding: AudioEncoding { max_bitrate: 510_000 }.into(),
    dtx: false,
    red: false,
    source: TrackSource::Microphone,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Audio(track), options).await?;

```

If you configure a high bitrate, we recommend testing under real-world conditions to find what settings work best for your use case.

## Audio RED

REDundant Encoding is a technique to improve audio quality by sending multiple copies of the same audio data in different packets. This is useful in lossy networks where packets may be dropped. The receiver can then use the redundant packets to reconstruct the original audio packet.

Redundant encoding increases bandwidth usage in order to achieve higher audio quality. LiveKit recommends enabling this feature because audio glitches are so distracting that the tradeoff is almost always worth it. If your use case prioritizes bandwidth and can tolerate audio glitches, you can disable RED.

#### Disabling Audio RED when publishing

You can disable Audio RED when publishing new audio tracks:

**React**:

```js
const localParticipant = useLocalParticipant();

const audioTrack = await createLocalAudioTrack();
const audioPublication = await localParticipant.publishTrack(audioTrack, {
  red: false,
});

```

---

**JavaScript**:

```js
const audioTrack = await createLocalAudioTrack();
const audioPublication = await room.localParticipant.publishTrack(audioTrack, {
  red: false,
});

```

---

**Swift**:

```swift
let audioTrack = LocalAudioTrack.createTrack()
let audioPublication = room.localParticipant.publish(audioTrack: audioTrack, options: AudioPublishOptions(red: false))

```

---

**Rust**:

```rust
let source = NativeAudioSource::new(AudioSourceOptions::default(), 48_000, 1, 1000);
let track = LocalAudioTrack::create_audio_track("microphone", RtcAudioSource::Native(source));

let options = TrackPublishOptions {
    red: false,
    source: TrackSource::Microphone,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Audio(track), options)
    .await?;

```

---

**Android**:

```kotlin
val audioTrack = localParticipant.createAudioTrack()
coroutineScope.launch {
  val publication = localParticipant.publishAudioTrack(
      track = localAudioTrack,
      red = false
  )
}

```

---

**C++**:

```cpp
auto source = std::make_shared<livekit::AudioSource>(48000, 1);
auto audio_track = livekit::LocalAudioTrack::createLocalAudioTrack("audio", source);

livekit::TrackPublishOptions options;
options.source = livekit::TrackSource::SOURCE_MICROPHONE;
options.red = false;

if (auto lp = room->localParticipant().lock()) {
  lp->publishTrack(audio_track, options);
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

```

---

#### Stream export & import

---

## Stream export & import overview

## Overview

LiveKit provides export and import services to export content to external platforms and import streams from other sources.

## Stream export & import components

Export room content to files and streaming platforms or import external streams into LiveKit rooms.

| Component | Description | Use cases |
| --- | --- | --- |
| **Egress** | Export and record rooms or individual tracks to MP4 files, HLS segments, or livestreaming platforms via RTMP. | Recording meetings, exporting individual participant tracks, and livestreaming to YouTube/Twitch. |
| **Ingress** | Import live video streams from RTMP, WHIP, HTTP media files, or SRT sources into LiveKit rooms with automatic transcoding. | Integrating OBS Studio streams, importing media files, and bringing non-WebRTC sources into rooms. |

## In this section

Learn how to export and import streams.

- **[Egress](https://docs.livekit.io/transport/media/ingress-egress/egress.md)**: Use LiveKit's egress service to record or livestream a room.

- **[Ingress](https://docs.livekit.io/transport/media/ingress-egress/ingress.md)**: Use LiveKit's ingress service to bring live streams from non-WebRTC sources into LiveKit rooms.

---

##### Egress

---

## Egress overview

## Overview

LiveKit Egress gives you a powerful and consistent set of APIs to export any room or individual tracks from a LiveKit session. It supports recording to an MP4 file or HLS segments, as well as exporting to live streaming services like YouTube Live, Twitch, and Facebook via RTMP.

For LiveKit Cloud customers, egress is available for your project without any additional configuration. If you're self-hosting LiveKit, egress must be [deployed](https://docs.livekit.io/transport/self-hosting/egress.md) separately.

## Egress sources

Start an egress with [`StartEgress`](https://docs.livekit.io/reference/other/egress/api.md#startegress) and set one of three sources, which determines what gets captured. The five source-specific egress APIs they replace are deprecated.

| Source | Description | Use cases |
| --- | --- | --- |
| [**TemplateSource**](https://docs.livekit.io/reference/other/egress/api.md#templatesource) | Export an entire room's video and/or audio using a web layout rendered by Chrome. Tied to a room's lifecycle and stops automatically when the room ends. Composition templates are customizable web pages that can be hosted anywhere.

Replaces the `StartRoomCompositeEgress` API. | Recording meetings for team members to watch later, capturing all participants and interactions in a room. |
| [**WebSource**](https://docs.livekit.io/reference/other/egress/api.md#websource) | Record and export any web page. Similar to a template source, but isn't tied to a LiveKit room and can record non-LiveKit content.

Replaces the `StartWebEgress` API. | Restreaming content from a third-party source to YouTube and Twitch, recording external web applications. |
| [**MediaSource**](https://docs.livekit.io/reference/other/egress/api.md#mediasource) | Capture tracks straight from a room through the SDK, with no browser. Select a participant's camera or screen share, or an individual track, and route each participant's audio to a specific channel with [`AudioConfig`](https://docs.livekit.io/reference/other/egress/api.md#audioconfig). Can also export a single video track without transcoding.

Replaces the `StartParticipantEgress`, `StartTrackCompositeEgress`, and `StartTrackEgress` APIs. | Recording individual participants in online classes, exporting specific tracks for post-production, recording an agent and a caller on separate channels. |

By default a media source decodes and re-encodes what it captures. To export a single video track without transcoding, set the `PASSTHROUGH` encoding preset, which writes the track in its native container. Only video tracks skip transcoding. Egress decodes audio tracks and re-encodes them as stereo Opus. Passthrough captures one track to one file, so it can't be combined with stream, segment, or image outputs. For a full list of constraints, see [StartEgress](https://docs.livekit.io/reference/other/egress/api.md#startegress).

Auto egress is a separate configuration path. It starts recording automatically when a room is created. Configure the `egress` field in `CreateRoom` to record the room as a composite and each published track separately, without any manual API call. To learn more, see [Auto egress](https://docs.livekit.io/transport/media/ingress-egress/egress/autoegress.md).

## Audio-only recordings

Audio-only egress is [billed at a lower rate](https://livekit.com/pricing) than video, but requires using a source that supports audio-only processing.

There are two options:

- For a single mixed audio file from a room, use a [`TemplateSource`](https://docs.livekit.io/reference/other/egress/api.md#templatesource) with `audio_only=true`. Don't set `layout` or `custom_base_url` as these parameters force the recording through the video pipeline.
- To capture participant audio directly (including routing each participant to a separate channel), use a [`MediaSource`](https://docs.livekit.io/reference/other/egress/api.md#mediasource) with [`AudioConfig`](https://docs.livekit.io/reference/other/egress/api.md#audioconfig) and no video selector.

Using the deprecated source-specific egress APIs, the equivalents are [RoomComposite egress](https://docs.livekit.io/transport/media/ingress-egress/egress/composite-recording.md#roomcomposite-egress) with `audio_only=true`, and [Track egress](https://docs.livekit.io/transport/media/ingress-egress/egress/track.md) started once per track.

## Service architecture

Depending on your request type, the Egress service either launches a web template in Chrome and connects to the room (for example, for room composite requests), or it uses the SDK directly (for track and track composite requests). It uses GStreamer to encode, and can output to a file or to one or more streams.

![Egress instance](/images/diagrams/egress-instance.svg)

## Server-side subscription management

When egress runs, it joins the room as a participant with `kind = EGRESS` and subscribes only to the tracks it needs to fulfill the request. For example, a `TrackEgress` started for an audio track subscribes to that single track. Calling [`UpdateSubscriptions`](https://docs.livekit.io/reference/other/roomservice-api.md#updatesubscriptions) against an egress participant overrides those subscriptions, so the egress records whatever tracks the API call subscribes it to (for example, video) instead of what was originally requested (that is, audio).

If you have a server-side subscription manager that adjusts subscriptions for participants in a room, filter on [`ParticipantInfo.kind`](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#types-of-participants) and skip `EGRESS` participants. The same applies to other non-human participant kinds your subscription logic doesn't model — typically `INGRESS` and `AGENT`.

## Additional resources

The following topics provide more in-depth information about the various egress types.

- **[Room composite and web egress](https://docs.livekit.io/transport/media/ingress-egress/egress/composite-recording.md)**: Composite recording using a web-based recorder. Export an entire room or any web page.

- **[Participant and track composite egress](https://docs.livekit.io/transport/media/ingress-egress/egress/participant.md)**: Record a participant's audio and video tracks. Use TrackComposite egress for fine-grained control over tracks.

- **[Track egress](https://docs.livekit.io/transport/media/ingress-egress/egress/track.md)**: Export a single track. Egress doesn't transcode video tracks.

- **[Auto egress](https://docs.livekit.io/transport/media/ingress-egress/egress/autoegress.md)**: Automatically start recording when a room is created.

- **[Output and stream types](https://docs.livekit.io/transport/media/ingress-egress/egress/outputs.md)**: Sync and export one audio and one video track together. Transcoding and multiplexing happen automatically.
