
## C++ quickstart

## Overview

The C++ SDK connects native desktop, server, robotics, and embedded applications to LiveKit rooms.

### Supported platforms

The SDK is built and released for the following platforms:

| Platform | Architecture |
| --- | --- |
| Windows | x64 |
| Linux | x86_64 and ARM |
| macOS | x86_64 and ARM |
| Nvidia Jetson | ARM |
| Raspberry Pi | ARM |

If no prebuilt release asset matches your platform, `LiveKitSDK.cmake` fails during CMake configure. In that case, build the SDK from source and use `LIVEKIT_LOCAL_SDK_DIR`.

## Install the C++ SDK

The easiest way to consume the SDK is to use a prebuilt release. The [C++ example collection](https://github.com/livekit-examples/cpp-example-collection) includes a [CMake helper](https://github.com/livekit-examples/cpp-example-collection/blob/main/cmake/LiveKitSDK.cmake) that downloads the matching prebuilt SDK archive during CMake configure and makes `find_package(LiveKit CONFIG REQUIRED)` work. It also lets you point at a local C++ SDK install.

1. Copy [`cmake/LiveKitSDK.cmake`](https://github.com/livekit-examples/cpp-example-collection/blob/main/cmake/LiveKitSDK.cmake) into your project's `cmake/` directory.
2. Include the helper in your app's `CMakeLists.txt` file:

   ```cmake
   cmake_minimum_required(VERSION 3.20)
   project(livekit_cpp_quickstart LANGUAGES CXX)

   set(CMAKE_CXX_STANDARD 17)
   set(CMAKE_CXX_STANDARD_REQUIRED ON)

   list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")

   if(LIVEKIT_LOCAL_SDK_DIR)
     list(PREPEND CMAKE_PREFIX_PATH "${LIVEKIT_LOCAL_SDK_DIR}")
   else()
     include(LiveKitSDK)
     livekit_sdk_setup(
       VERSION "${LIVEKIT_SDK_VERSION}"
       SDK_DIR "${CMAKE_BINARY_DIR}/_deps/livekit-sdk"
       GITHUB_TOKEN "$ENV{GITHUB_TOKEN}"
     )
   endif()

   find_package(LiveKit CONFIG REQUIRED)

   add_executable(example example.cpp)
   target_link_libraries(example PRIVATE LiveKit::livekit)

   ```
3. Configure and build your project:

   ```bash
   cmake -S . -B build -DLIVEKIT_SDK_VERSION=latest
   cmake --build build

   ```

   > 💡 **Pin SDK versions**
   > 
   > Use a fixed version from the official [C++ SDK releases page](https://github.com/livekit/client-sdk-cpp/releases) for reproducible builds. The `latest` option queries the GitHub API and may need `GITHUB_TOKEN` in CI to avoid rate limits.

### Use a local SDK build

You may want to use a local SDK build to use a specific version of the SDK that is not yet released, or to test local changes to the SDK. To build the SDK from source, clone the [C++ SDK repository](https://github.com/livekit/client-sdk-cpp) with submodules and install it to a local prefix:

```bash
git clone --recurse-submodules https://github.com/livekit/client-sdk-cpp.git
cd client-sdk-cpp

# Build the SDK:
# --bundle installs the SDK bundle using 'cmake --install'
# --prefix specifies where to install the SDK
./build.sh release --bundle --prefix "$HOME/livekit-sdk"

```

Then configure your app with the local install prefix:

```bash
cmake -S . -B build -DLIVEKIT_LOCAL_SDK_DIR="$HOME/livekit-sdk"
cmake --build build

```

## Connecting to LiveKit

The following example connects to a room and publishes synthetic audio and video tracks. It generates a sine wave and a moving color pattern so you can verify publishing without device capture.

For a production app, make the following changes:

- [Generate tokens](https://docs.livekit.io/frontends/build/authentication/endpoint.md) on your server instead of embedding tokens in the app.
- Replace synthetic media generation with your own camera and microphone capture. For a complete SDL-based example, see [`simple_room`](https://github.com/livekit-examples/cpp-example-collection/tree/main/simple_room).

### Run an example

1. **Create a file** named `example.cpp` with the following content:

   ```cpp
   #include <atomic>
   #include <chrono>
   #include <cmath>
   #include <csignal>
   #include <cstdint>
   #include <cstdlib>
   #include <exception>
   #include <iostream>
   #include <memory>
   #include <thread>
   #include <vector>

   #include "livekit/livekit.h"

   namespace {

   std::atomic<bool> g_running{true};

   void handleSignal(int) { g_running.store(false); }

   void generateAudio(const std::shared_ptr<livekit::AudioSource>& audio_source) {
     constexpr int kSampleRate = 48000;
     constexpr int kChannels = 1;
     constexpr int kSamplesPer10Ms = kSampleRate / 100;
     constexpr double kFrequencyHz = 440.0;
     constexpr double kPi = 3.14159265358979323846;

     std::uint64_t sample_index = 0;

     while (g_running.load()) {
       std::vector<std::int16_t> samples(kSamplesPer10Ms * kChannels);
       for (int i = 0; i < kSamplesPer10Ms; ++i) {
         const double t = static_cast<double>(sample_index++) / kSampleRate;
         const double value = std::sin(2.0 * kPi * kFrequencyHz * t);
         samples[i] = static_cast<std::int16_t>(value * 16000.0);
       }

       livekit::AudioFrame frame(std::move(samples), kSampleRate, kChannels, kSamplesPer10Ms);
       audio_source->captureFrame(frame);
       std::this_thread::sleep_for(std::chrono::milliseconds(10));
     }
   }

   void generateVideo(const std::shared_ptr<livekit::VideoSource>& video_source) {
     constexpr int kWidth = 1280;
     constexpr int kHeight = 720;
     constexpr int kFps = 30;

     int frame_count = 0;

     while (g_running.load()) {
       auto frame = livekit::VideoFrame::create(kWidth, kHeight, livekit::VideoBufferType::RGBA);
       std::uint8_t* pixels = frame.data();
       const auto hue = static_cast<std::uint8_t>((frame_count * 2) % 256);

       for (int y = 0; y < kHeight; ++y) {
         for (int x = 0; x < kWidth; ++x) {
           const int offset = (y * kWidth + x) * 4;
           pixels[offset] = static_cast<std::uint8_t>((x * 255) / kWidth);
           pixels[offset + 1] = static_cast<std::uint8_t>((y * 255) / kHeight);
           pixels[offset + 2] = hue;
           pixels[offset + 3] = 255;
         }
       }

       video_source->captureFrame(frame);
       ++frame_count;
       std::this_thread::sleep_for(std::chrono::milliseconds(1000 / kFps));
     }
   }

   } // namespace

   int main() {
     const char* url = std::getenv("LIVEKIT_URL");
     const char* token = std::getenv("LIVEKIT_TOKEN");
     if (url == nullptr || token == nullptr) {
       std::cerr << "Set LIVEKIT_URL and LIVEKIT_TOKEN environment variables\n";
       return 1;
     }

     std::signal(SIGINT, handleSignal);

     livekit::initialize(livekit::LogLevel::Info);

     auto room = std::make_unique<livekit::Room>();
     livekit::RoomOptions room_options;
     room_options.auto_subscribe = true;

     if (!room->connect(url, token, room_options)) {
       std::cerr << "Failed to connect\n";
       livekit::shutdown();
       return 1;
     }

     std::cout << "Connected to room\n";

     auto audio_source = std::make_shared<livekit::AudioSource>(48000, 1);
     auto audio_track = livekit::LocalAudioTrack::createLocalAudioTrack("audio", audio_source);

     livekit::TrackPublishOptions audio_options;
     audio_options.source = livekit::TrackSource::SOURCE_MICROPHONE;

     try {
       if (auto lp = room->localParticipant().lock()) {
         lp->publishTrack(audio_track, audio_options);
       }
       else
       {
         std::cerr << "Failed to get local participant\n";
         return 1;
       }
       std::cout << "Published audio track\n";
     } catch (const std::exception& error) {
       std::cerr << "Failed to publish audio: " << error.what() << "\n";
       return 1;
     }

     auto video_source = std::make_shared<livekit::VideoSource>(1280, 720);
     auto video_track = livekit::LocalVideoTrack::createLocalVideoTrack("video", video_source);

     livekit::TrackPublishOptions video_options;
     video_options.source = livekit::TrackSource::SOURCE_CAMERA;

     try {
       if (auto lp = room->localParticipant().lock()) {
         lp->publishTrack(video_track, video_options);
       }
       else
       {
         std::cerr << "Failed to get local participant\n";
         return 1;
       }
       std::cout << "Published video track\n";
     } catch (const std::exception& error) {
       std::cerr << "Failed to publish video: " << error.what() << "\n";
       return 1;
     }

     std::thread audio_thread(generateAudio, audio_source);
     std::thread video_thread(generateVideo, video_source);

     std::cout << "Streaming synthetic audio and video. Press Ctrl+C to stop.\n";
     while (g_running.load()) {
       std::this_thread::sleep_for(std::chrono::milliseconds(100));
     }

     if (audio_thread.joinable()) {
       audio_thread.join();
     }
     if (video_thread.joinable()) {
       video_thread.join();
     }

     room.reset();
     livekit::shutdown();
     return 0;
   }

   ```
2. **Set environment variables** with your LiveKit server URL and access token:

   ```bash
   export LIVEKIT_URL=wss://your-livekit-server.com
   export LIVEKIT_TOKEN=your-access-token

   ```
3. **Run the example**:

   ```bash
   ./build/example

   ```

   The program connects to a LiveKit room and streams a 440 Hz sine wave audio tone and an animated color gradient video. Press `Ctrl+C` to stop.

> ℹ️ **Capturing real media**
> 
> The SDK accepts raw audio and video frames from your application. It doesn't open the camera or microphone for you. For physical device capture, see the [`simple_room`](https://github.com/livekit-examples/cpp-example-collection/tree/main/simple_room) example, which uses SDL3.

## Permissions and entitlements

Most C++ applications don't need operating system permission prompts unless the app accesses physical microphones, cameras, screens, or other devices. Headless or synthetic sources don't require special device permissions.

Microphone or camera capture:

| Operating system | Required permissions |
| --- | --- |
| **macOS** | Add `NSMicrophoneUsageDescription` and `NSCameraUsageDescription` to your app bundle when applicable. |
| **Windows/Linux** | Device permissions are typically managed by the OS, desktop session, container runtime, or user group membership. |

Screen capture:

| Operating system | Required permissions |
| --- | --- |
| **macOS** | Add Screen Recording permission for your app in System Settings. |
| **Windows/Linux** | Screen capture permissions are typically managed by the OS, desktop session, display server, or portal implementation. |

## Next steps

The following resources are useful for getting started with LiveKit on C++.

- **[Generating tokens](https://docs.livekit.io/frontends/build/authentication/endpoint.md)**: Guide to generating authentication tokens for your users.

- **[Basic room example](https://github.com/livekit-examples/cpp-example-collection/tree/main/basic_room)**: Minimal C++ example for connecting and publishing synthetic audio and video.

- **[Simple room example](https://github.com/livekit-examples/cpp-example-collection/tree/main/simple_room)**: SDL-based C++ example with real microphone and camera capture.

- **[RPC example](https://github.com/livekit-examples/cpp-example-collection/tree/main/simple_rpc)**: C++ example for registering RPC handlers and calling remote participants.

- **[Data streams example](https://github.com/livekit-examples/cpp-example-collection/tree/main/simple_data_stream)**: C++ example for text and byte streams with topics, metadata, and chunked payloads.

- **[C++ SDK](https://github.com/livekit/client-sdk-cpp)**: LiveKit C++ SDK source code and releases.

- **[C++ SDK reference](https://docs.livekit.io/reference/client-sdk-cpp)**: LiveKit C++ SDK reference docs.

---

### Media

---

## Media overview

## Overview

LiveKit provides realtime media exchange between participants using tracks. Each participant can [publish](https://docs.livekit.io/transport/media/publish.md) audio and video tracks and [subscribe](https://docs.livekit.io/transport/media/subscribe.md) to tracks from other participants.

### Concepts

The following concepts and use cases are intended to help you understand how to model your application.

#### Audio tracks

Audio tracks are typically published from your microphone and played back on the other participants' speakers. You can also produce custom audio tracks, for instance to add background music or other audio effects.

AI agents can consume an audio track to perform speech-to-text, and can publish their own audio track with synthesized speech or other audio effects.

#### Video tracks

Video tracks are usually published from a webcam or other video source, and rendered on the other participants' screens within your application's UI. LiveKit also supports screen sharing, which commonly results in two video tracks from the same participant.

AI agents can subscribe to video tracks to perform vision-based tasks, and can publish their own video tracks with synthetic video or other visual effects.

### Sample use cases

The following examples demonstrate how to model your application for different use cases.

#### AI voice agent

Each room has two participants: an end-user and an AI agent. They can have a natural conversation with the following setup:

- **End-user**: publishes their microphone track and subscribes to the AI agent's audio track
- **AI agent**: subscribes to the user's microphone track and publishes its own audio track with synthesized speech

The UI may be a simple audio visualizer showing that the AI agent is speaking.

#### Video conference

Each room has multiple users. Each user can publish audio and video tracks and subscribe to tracks from other users. In the UI, the room is typically displayed as a grid of video tiles.

#### Livestreaming

Each room has one broadcaster and a significant number of viewers. The broadcaster publishes audio and video tracks. The viewers subscribe to the broadcaster's tracks but do not publish their own. Interaction is typically performed with a chat component.

An AI agent may also join the room to publish live captions.

#### AI camera monitoring

Each room has one camera participant that publishes its video track, and one agent that monitors the camera feed and calls out to an external API to take action based on contents of the video feed (e.g. send an alert).

Alternatively, one room can have multiple cameras and an agent that monitors all of them, or an end-user could also optionally join the room to monitor the feeds alongside the agent.

## Realtime media components

The following components are available to help you build your application.

| Feature | Description | Use cases |
| --- | --- | --- |
| **Camera & microphone** | Publish realtime audio and video from any device with automatic permission handling and device management. | Video conferencing, voice calls, and applications requiring camera and microphone access. |
| **Screen sharing** | Share your screen as a video track across all platforms, with browser audio support. | Presentations, remote assistance, and collaborative applications. |
| **Subscribing to tracks** | Play and render realtime media tracks with automatic subscription, adaptive streaming, and quality controls. | Video playback, audio rendering, and dynamic quality adjustment based on UI visibility. |
| **Processing raw tracks** | Read, process, and publish raw media tracks and files with frame-level control. | Media processing pipelines, custom effects, and file-based media publishing. |
| **Publishing pre-encoded video** | Publish video from an encoder or device without needing to transcode. | Hardware encoders, existing media pipelines, and cameras that produce encoded video. |
| **Frame metadata** | Attach and read per-frame timestamps, IDs, and custom data on video tracks. | Frame-accurate timing, latency measurement, and per-frame application data. |
| **Noise & echo cancellation** | Default (WebRTC) noise and echo cancellation on all deployments; enhanced models (ai-coustics and Krisp) on LiveKit Cloud. Self-hosted deployments can use ai-coustics with their own license key. | Voice AI applications, video conferencing, and high-quality audio streaming. |
| **Codecs & more** | Configure video codecs, simulcast, dynacast, and hi-fi audio settings for optimal quality. | High-quality streaming, bandwidth optimization, and advanced video configurations. |
| **Stream export & import** | Export room content to files and streaming platforms or import external streams into LiveKit rooms. | Recording meetings, livestreaming to YouTube/Twitch, and integrating OBS Studio streams. |

## In this section

Learn how to work with realtime media tracks.

- **[Camera & microphone](https://docs.livekit.io/transport/media/publish.md)**: Publish realtime audio and video from any device.

- **[Screen sharing](https://docs.livekit.io/transport/media/screenshare.md)**: Publish your screen with LiveKit.

- **[Subscribing to tracks](https://docs.livekit.io/transport/media/subscribe.md)**: Play and render realtime media tracks in your application.

- **[Processing raw tracks](https://docs.livekit.io/transport/media/raw-tracks.md)**: How to read, process, and publish raw media tracks and files.

- **[Publishing pre-encoded video](https://docs.livekit.io/transport/media/pre-encoded.md)**: Publish encoded video without transcoding.

- **[Frame metadata](https://docs.livekit.io/transport/media/frame-metadata.md)**: Attach and read per-frame timestamps, IDs, and custom data on video tracks.

- **[Noise & echo cancellation](https://docs.livekit.io/transport/media/noise-cancellation.md)**: Default (WebRTC) and enhanced (LiveKit Cloud) noise and echo cancellation.

- **[Codecs & more](https://docs.livekit.io/transport/media/advanced.md)**: Advanced audio and video topics.

- **[Stream export & import](https://docs.livekit.io/transport/media/ingress-egress.md)**: Export and import streams to and from LiveKit rooms.
