
## Virtual avatars

## Overview

Give your agent a visual presence with a virtual avatar from a supported provider. The avatar video is rendered just like any other video track, and the [starter apps](https://docs.livekit.io/frontends/start/starter-apps.md) include built-in support.

## How it works

Virtual avatar plugins run alongside your agent and generate a video stream based on the agent's audio output. The avatar video is published as a track in the LiveKit room, and your frontend renders it just like any other video track using the LiveKit SDKs.

This means your existing frontend code for handling video tracks works with virtual avatars without modification.

## Supported providers

LiveKit provides avatar plugins for several providers. Each plugin handles the integration with the avatar service and publishes the resulting video to the room.

- **[Virtual avatars](https://docs.livekit.io/agents/integrations/avatar.md)**: See the full list of supported avatar providers and learn how to integrate them with your agent.

## Rendering avatars in your frontend

Since avatar video is published as a standard video track, you can render it using the same components and APIs you use for any other video. Use the component SDKs or the lower-level track APIs to display the avatar in your UI.

- **[Media tracks](https://docs.livekit.io/transport/media.md)**: Learn how to subscribe to and render video tracks in your frontend.

- **[UI components](https://docs.livekit.io/frontends/agents-ui.md)**: Pre-built components for rendering media in your agent frontend.

---

#### Hardware & devices

---

## Hardware & devices frontends

## Overview

LiveKit Agents integrate with physical devices to enable hardware-based agent interactions. A variety of platforms are supported, from embedded Linux systems to ESP32 microcontrollers.

## Supported platforms

LiveKit provides SDKs for building hardware frontends that connect embedded devices and microcontrollers to agents. These SDKs handle audio capture, playback, and realtime communication, making it straightforward to integrate agents into physical products and IoT devices.

### Embedded Linux

Use the Python SDK or Rust SDK to interface with local audio capture and playback devices and connect to an agent. Both SDKs support AEC (acoustic echo cancellation) to ensure audio played through speakers doesn't get picked up again by the microphone.

#### Python SDK

The [LiveKit Python SDK](https://github.com/livekit/python-sdks) publishes audio and video tracks to a room. It includes a `MediaDevices` helper class that simplifies setting up capture and playback devices.

#### Rust SDK

The [LiveKit Rust SDK](https://github.com/livekit/rust-sdks) publishes audio and video tracks to a room.

### ESP32 microcontrollers

The [LiveKit ESP32 SDK](https://github.com/livekit/client-sdk-esp32) enables ESP32 S3 and P4 series microcontrollers to connect to LiveKit and interact with an agent from low-cost embedded devices.

ESP32 devices must have audio capture from both the microphone and the speaker output to use AEC features.

For supported chips, development boards, and the SDK architecture, see [ESP32 microcontrollers](https://docs.livekit.io/frontends/build/hardware/esp32.md).
