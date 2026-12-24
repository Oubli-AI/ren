
## Voice interactions for robots

## Overview

Enable natural voice commands and interactions between a robot and the people around it. With the [LiveKit Agents framework](https://docs.livekit.io/agents.md), you can add high-level voice control to any robot, so an operator or bystander can direct it in plain language.

## Common patterns

Voice apps commonly combine several capabilities:

- **Voice commands**: Tool calls from the agent trigger robot actions over RPC.
- **Conversational feedback**: The robot responds and reports status in natural language.
- **Long-running actions**: Run a robot action in the background using [async tools](https://docs.livekit.io/agents/logic/tools/async.md) so the agent keeps talking while the work completes.
- **Multiple speakers**: Use [speaker diarization](https://docs.livekit.io/agents/models/stt/diarization.md) to tell speakers apart when several people talk to the robot, and focus on the primary speaker while ignoring background chatter.

## Next steps

For implementation details, follow the Agents guides:

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Build a voice agent that listens, responds, and calls tools.

- **[Agents overview](https://docs.livekit.io/agents.md)**: Learn how the LiveKit Agents framework connects voice models to your app.

---

### Realtime Media & Data

---

## Realtime media and data for robotics

## Overview

Robotics apps move a continuous flow of video and data between robots and the cloud: camera views, sensor readings, control commands, and telemetry. This section covers how to publish that media and data with LiveKit, and how to tune the pipeline for the low latency that teleoperation and remote inference require.

## In this section

- **[Publishing video](https://docs.livekit.io/robotics/media/video.md)**: Publish camera views from a robot and subscribe to them from an operator app, with hardware-accelerated encoding and per-frame metadata.

- **[Publishing data](https://docs.livekit.io/robotics/media/data.md)**: Exchange sensor readings, control commands, and shared state between robots and operators.

- **[Performance](https://docs.livekit.io/robotics/media/performance.md)**: Tune LiveKit for the lowest possible latency with low latency mode and transport stats.

---

#### Publishing video

---

## Publishing video overview

## Overview

LiveKit carries video as tracks. A robot publishes one track per camera view, and each operator subscribes to the views it needs. LiveKit encodes raw frames or forwards pre-encoded frames, then sends the video to each subscriber.

Publishing from a robot means capturing frames in your own code and pushing them into a video source. Your app controls the camera and the capture format. LiveKit handles encoding, simulcast, and delivery, or it accepts frames that your app already encoded.

Video latency dictates how quickly an operator can react to what the robot sees. Encode in hardware where the platform provides it, and attach capture timestamps when you need to align frames with other sensor data.

## In this section

- **[Video tracks](https://docs.livekit.io/robotics/media/video/video-tracks.md)**: Publish frames from a camera or other local source, and subscribe to frames from another participant.

- **[Hardware encoder support](https://docs.livekit.io/robotics/media/video/encoders.md)**: Use hardware video encoders to minimize encoding latency on supported platforms.

- **[Pre-encoded video](https://docs.livekit.io/transport/media/pre-encoded.md)**: Publish output from an encoder or encoded camera without an extra transcode step.

- **[Timestamps and frame metadata](https://docs.livekit.io/robotics/media/video/metadata.md)**: Attach timestamps and metadata to published frames to correlate video with sensor data.
