
## ESP32 microcontrollers

## Overview

The [ESP32 SDK](https://github.com/livekit/client-sdk-esp32) makes it possible to connect low-cost microcontrollers to LiveKit servers, so you can stream video, audio and data, and connect to voice and video AI agents.

This SDK supports audio streaming with the Opus codec and video streaming with the H.264 codec, as well as RPCs for interacting with hardware peripherals via AI agents.

Note that the ESP32 SDK has several important limitations. It supports only ESP32-S3 and ESP32-P4 chips. Media publishing and subscription support is limited as follows:

- **Publishing**: Supports up to 1 video track and 1 audio track.
- **Subscribing**: Supports 1 audio track. Video track subscriptions are not currently supported.

> 🔥 **Video resolution limits**
> 
> For supported video resolutions for each chip, refer to [this blog post](https://developer.espressif.com/blog/2025/07/esp-h264-use-tips/). These numbers are theoretical maximums and do not take into account the overhead introduced by the LiveKit SDK.

## Use cases

The ESP32 SDK supports a variety of use cases for connected devices:

- Voice AI enabled devices
  - Children's interactive toys
  - Smart assistant devices
- AI enabled security cameras
- Video doorbell systems
- Agent-enabled kiosks
- Teleoperation of robots or drones

## Desktop comparison

The ESP32 SDK is designed for resource-constrained embedded devices and differs from desktop SDKs in several important ways to optimize for memory and processing constraints.

### Low-level capture and render

To allow the SDK to support any ESP32-based board, it delegates the responsibility of configuring the capture and render pipelines to your application.

### Room state management

On other platforms, LiveKit retains room and participant state internally. In contrast, the ESP32 SDK maintains minimal state internally to reduce allocations your application might not need. Instead, mid-level events are dispatched to your application when changes occur, most notably, `on_participant_info` and `on_room_info`. When an update is received, your application can copy any fields it needs to retain; the event payload is deallocated after the handler returns.

## Architecture

The ESP32 LiveKit SDK is built on top of core components from the Espressif ecosystem and is designed to be agnostic to the A/V peripherals on the board.

### Underlying components

The ESP32 SDK is built on top of these core capture and render components:

- [`esp_capture`](https://components.espressif.com/components/espressif/esp_capture/): Handles capture from A/V input peripherals: camera and microphone (via audio codec)
- [`av_render`](https://components.espressif.com/components/tempotian/av_render/versions/0.9.1/readme): Handles rendering to A/V output peripherals: display and speaker (via audio codec)

Together, these components enable capture/render from a wide range of hardware and interfaces (for example, I2S, SPI, MIPI, USB).

### SDK design

The LiveKit SDK itself is agnostic to the A/V peripherals on the board. When initializing a room, you provide pre-configured capture and render handles for the hardware available on your board using `esp_capture_handle_t` and `av_render_handle_t`, respectively.

### Accessing A/V peripherals

To configure a capture and render handle, you'll need to obtain handles for the A/V peripherals available through your board. There are two options for this:

- **Use a BSP (board support package)**: A board support package handles initialization of and provides access to onboard peripherals. Pre-made BSPs for popular Espressif and M5Stack development boards live in [`esp-bsp`](https://github.com/espressif/esp-bsp). Waveshare also maintains BSPs for their board in [this repo](https://github.com/waveshareteam/Waveshare-ESP32-components/tree/781c68164378de68654a7bcd9a301dfded067a96). For custom boards, you can fork one of the existing BSPs and modify as necessary to support custom peripherals and pin assignments. Recommended for production.
- **Use the Espressif codec_board component**: The `codec_board` component provides out-of-the-box configuration for many popular development boards. Available at [`codec_board`](https://components.espressif.com/components/tempotian/codec_board/). Useful for rapid development and easily running the same application on multiple boards.

## Development boards

To get started with the ESP32 SDK, you'll need a suitable development board equipped with the media peripherals required for your application.

Supported development boards:

| Manufacturer | Name | Chip |
| --- | --- | --- |
| Espressif | [Korvo-2](https://docs.espressif.com/projects/esp-adf/en/latest/design-guide/dev-boards/user-guide-esp32-s3-korvo-2.html) | ESP32-S3 |
| Espressif | [Box-3](https://www.espressif.com/en/dev-board/esp32-s3-box-3-en) | ESP32-S3 |
| Espressif | [VoCat](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp-vocat/) | ESP32-S3 |
| Espressif | [P4-Function-EV-Board](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32p4/esp32-p4-function-ev-board/user_guide.html) | ESP32-P4 |
| M5Stack | [Tab5](https://shop.m5stack.com/products/m5stack-tab5-iot-development-kit-esp32-p4?srsltid=AfmBOorUE3zKJYWZUGMkAAhWfBmGsiW5FmnvR0XwL5dmT6dNN2FCabZ2) | ESP32-P4 |
| DFRobot | [FireBeetle 2](https://www.dfrobot.com/product-2915.html?srsltid=AfmBOopcrAkzANCkeXX05aDUIIuPd_xQasDzquc6FTDlI08i9IDVdYdr) | ESP32-P4 |
| Waveshare | [AMOLED Touch Watch](https://www.waveshare.com/product/esp32-s3-touch-amoled-2.06.htm) | ESP32-S3 |

---

### Agents UI Components

---

## Agents UI components

![Screenshot of Agents UI components used in our agent starter React app](/images/agents/start/frontend/agent-starter-react-screenshot-dark.png)

## Overview

[Agents UI](https://docs.livekit.io/reference/components/agents-ui.md) is a component library built on top of [Shadcn](https://ui.shadcn.com/) and [AI Elements](https://ai-sdk.dev/elements) to accelerate the creation of agentic applications built with LiveKit's realtime platform. It provides pre-built components for controlling IO, managing sessions, rendering transcripts, visualizing audio streams, and more.

## Installation

You can install Agents UI components using the Shadcn CLI. First, set up shadcn in your project and add the Agents UI registry:

```bash
npx shadcn@latest init
npx shadcn@latest registry add @agents-ui

```

Then install components individually:

```bash
npx shadcn@latest add @agents-ui/{component-name}

```

Or install every Agents UI component at once with:

```bash
npx shadcn@latest add @agents-ui/all

```

> ℹ️ **Note**
> 
> The `nextjs-api-token-route` helper is excluded from `@agents-ui/all`. Add it separately if you need it for your Next JS application.

After installation, components are available in your project's `components/agents-ui` directory with full source code that you can customize.

- **[Agents UI reference](https://docs.livekit.io/reference/components/agents-ui.md)**: Complete reference documentation for Agents UI components.

- **[GitHub repository](https://github.com/livekit/components-js/tree/main/packages/shadcn)**: Open source Agents UI component code.

## Other UI component SDKs

LiveKit also provides component libraries for other frameworks. While these are not agents-specific, they include useful components for building realtime applications:

| Framework | Description |
| --- | --- |
| **[React components](https://docs.livekit.io/reference/components/react.md)** | Low-level React components and hooks for building realtime audio and video applications with LiveKit's platform primitives. |
| **[Swift components](https://livekit.github.io/components-swift/documentation/livekitcomponents)** | SwiftUI components for iOS, macOS, visionOS, and tvOS applications with native platform integration. |
| **[Android components](https://docs.livekit.io/reference/components/android.md)** | Jetpack Compose components for Android applications with Material Design integration. |
| **[Flutter components](https://github.com/livekit/components-flutter)** | Flutter widgets for cross-platform mobile and desktop applications. |

## In this section

Agents UI organizes components into the following categories. Each category page explains what the components do, when to use them, and includes live previews.

| Category | What it includes | When to use |
| --- | --- | --- |
| **[Media controls](https://docs.livekit.io/frontends/agents-ui/media-controls.md)** | AgentControlBar, AgentTrackControl, AgentTrackToggle, AgentDisconnectButton, StartAudioButton | Give users control over microphone, camera, session disconnect, and browser audio playback. |
| **[Audio visualizer](https://docs.livekit.io/frontends/agents-ui/audio-visualizer.md)** | AgentAudioVisualizerBar, Grid, Radial, Wave, Aura | Give your voice agent a visual presence with animated visualizations driven by audio data and agent state. |
| **[Chat components](https://docs.livekit.io/frontends/agents-ui/chat.md)** | AgentChatTranscript, AgentChatIndicator | Display realtime conversation transcripts, text messages, and typing indicators. |
