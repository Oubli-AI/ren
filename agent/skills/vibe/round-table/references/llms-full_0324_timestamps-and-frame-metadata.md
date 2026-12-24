
## Timestamps and frame metadata

## Overview

Frame metadata provides optional per-frame fields for a video track, including a capture timestamp from your own clock, a frame ID, and a small binary payload. WebRTC's RTP timestamp is used for playback synchronization; it doesn't record when your sensor captured a frame or correspond to a ground-truth clock such as GPS or PTP. Frame metadata lets you correlate video frames with other data in your robotics system.

For how it works, the available fields, SDK support, and publish and subscribe examples in every SDK, see [Frame metadata](https://docs.livekit.io/transport/media/frame-metadata.md).

## Use cases

Frame metadata supports robotics workflows that depend on per-frame correlation:

- **Sensor alignment:** Stamp each frame with a ground-truth timestamp so video can be aligned with LiDAR, IMU, and other sensor streams on a shared timeline.
- **Glass-to-glass latency:** Stamp each frame with its exposure time to measure latency across capture, encoding, network transmission, decoding, and rendering.
- **Frame-accurate correlation:** Include a frame ID so consumers can match a frame to inference results produced elsewhere without maintaining a separate synchronization channel.
- **Device state:** Attach per-frame state, such as the joint positions of the arm holding the camera, so it stays associated with the frame instead of requiring correlation later.

## Additional resources

- **[Frame metadata](https://docs.livekit.io/transport/media/frame-metadata.md)**: Full frame metadata API, fields, SDK support, and publish and subscribe examples.

---

#### Publishing data

---

## Publishing data overview

## Overview

LiveKit provides several APIs for exchanging realtime data between participants in a room. Each API is designed for a specific communication pattern, including continuous streaming, reliable message delivery, request-response interactions, and shared state synchronization.

## Realtime data components

Choose a data API based on how the robot and operator need to communicate.

| Component | Description | Use cases |
| --- | --- | --- |
| **[Data tracks](https://docs.livekit.io/robotics/media/data/data-tracks.md)** | Stream continuous realtime binary data between participants. | Sensor streams, teleoperation control input, telemetry, and non-standard media such as MJPEG. |
| **[Remote procedure calls](https://docs.livekit.io/robotics/media/data/rpc.md)** | Invoke an operation on another participant and await the result. | Behaviors, policy execution, device queries. |
| **[Participant attributes](https://docs.livekit.io/robotics/media/data/participant-attributes.md)** | Synchronize participant state across the room. | Robot status, roles, permissions. |
| **[Reliable text & byte streams](https://docs.livekit.io/transport/data/byte-streams.md)** | Transfer large text or binary payloads reliably. | Files, logs, maps, LLM output. |
