
## Connecting to LiveKit

## Overview

You connect to LiveKit through a `Room` object. A [room](https://docs.livekit.io/intro/basics/rooms-participants-tracks/rooms.md) is a core concept that represents an active LiveKit session. Your app joins a room — either one it creates or an existing one — as a participant.

Participants can be users, AI agents, devices, or other programs. Each participant can publish audio, video, and data, and can selectively subscribe to tracks published by others.

LiveKit SDKs provide a unified API for joining rooms, managing participants, and handling media tracks and data channels.

## Install the LiveKit SDK

LiveKit includes open source SDKs for every major platform including JavaScript, Swift, Android, React Native, Flutter, and Unity.

**JavaScript**:

Install the LiveKit SDK and optional React Components library:

```shell
npm install livekit-client @livekit/components-react @livekit/components-styles --save

```

The SDK is also available using `yarn` or `pnpm`.

For more details, see the dedicated quickstart for [React](https://docs.livekit.io/transport/sdk-platforms/react.md).

---

**Swift**:

Add the Swift SDK and the optional Swift Components library to your project using Swift Package Manager. The package URLs are:

- [https://github.com/livekit/client-sdk-swift](https://github.com/livekit/client-sdk-swift)
- [https://github.com/livekit/components-swift](https://github.com/livekit/components-swift)

See [Adding package dependencies to your app](https://developer.apple.com/documentation/xcode/adding-package-dependencies-to-your-app) for more details.

You must also declare camera and microphone permissions, if needed in your `Info.plist` file:

```xml
<dict>
...
<key>NSCameraUsageDescription</key>
<string>$(PRODUCT_NAME) uses your camera</string>
<key>NSMicrophoneUsageDescription</key>
<string>$(PRODUCT_NAME) uses your microphone</string>
...
</dict>

```

For more details, see the [Swift quickstart](https://docs.livekit.io/transport/sdk-platforms/swift.md).

---

**Android**:

The LiveKit SDK and components library are available as Maven packages.

```groovy
dependencies {
  implementation "io.livekit:livekit-android:2.+"
  implementation "io.livekit:livekit-android-compose-components:1.+"
}

```

See the [Android SDK releases page](https://github.com/livekit/client-sdk-android/releases) for information on the latest version of the SDK.

You must add JitPack as one of your repositories. In your `settings.gradle` file, add the following:

```groovy
dependencyResolutionManagement {
    repositories {
        //...
        maven { url 'https://jitpack.io' }
    }
}

```

---

**React Native**:

Install the React Native SDK with NPM:

```shell
npm install @livekit/react-native @livekit/react-native-webrtc livekit-client

```

Check out the dedicated quickstart for [Expo](https://docs.livekit.io/transport/sdk-platforms/expo.md) or [React Native](https://docs.livekit.io/transport/sdk-platforms/react-native.md) for more details.

---

**Flutter**:

Install the latest version of the Flutter SDK and components library.

```shell
flutter pub add livekit_client livekit_components

```

You must declare camera and microphone permissions in your app. See the [Flutter quickstart](https://docs.livekit.io/transport/sdk-platforms/flutter.md) for more details.

---

**C++**:

Use CMake to install the LiveKit C++ SDK. See the [C++ quickstart](https://docs.livekit.io/transport/sdk-platforms/cpp.md) for the full installation flow.

---

**Unity**:

Use the Unity Package Manager to install the LiveKit Unity SDK. See the [Unity quickstart](https://docs.livekit.io/transport/sdk-platforms/unity.md#sdk-installation) for more details.

If your SDK isn't listed above, check out the full list of [platform-specific quickstarts](https://docs.livekit.io/transport/sdk-platforms.md) and [SDK reference docs](https://docs.livekit.io/reference.md) for more details.

LiveKit also has SDKs for realtime backend apps in Python, Node.js, Go, Rust, Ruby, and Kotlin. These are designed to be used with the [Agents framework](https://docs.livekit.io/agents.md) for realtime AI applications. For a full list of these SDKs, see [Server APIs](https://docs.livekit.io/reference.md#server-apis).

## Connect to a room

A room is created automatically when the first participant joins, and is automatically closed when the last non-agent participant leaves. Rooms are identified by name, which can be any unique string.

You must use a participant identity when you connect to a room. This identity can be any string, but must be unique to each participant.

> 💡 **Connecting to agents**
> 
> If you're building a 1:1 agent application, see the [Authentication overview](https://docs.livekit.io/frontends/build/authentication.md) to learn how to use Session APIs for simplified agent connection. The Session APIs handle token generation, room connection, and agent lifecycle automatically.

Connecting to a room requires two parameters:

- `wsUrl`: The WebSocket URL of your LiveKit server.

  > ℹ️ **Find your project URL**
  > 
  > LiveKit Cloud users can find their **Project URL** on the [Project Settings page](https://cloud.livekit.io/projects/p_/settings/project).
  > 
  > Self-hosted users who followed [this guide](https://docs.livekit.io/transport/self-hosting/local.md) can use `ws://localhost:7880` during development.
- `token`: A unique [access token](https://docs.livekit.io/frontends/authentication/tokens.md) which each participant must use to connect.

  The token encodes the room name, the participant's identity, and their permissions. For help generating tokens, see [Token creation](https://docs.livekit.io/frontends/authentication/tokens.md).

**JavaScript**:

```js
const room = new Room();
await room.connect(wsUrl, token);

```

---

**React**:

```js
// Using Session API (recommended)
const tokenSource = TokenSource.literal({ serverUrl: wsUrl, participantToken: token });
const session = useSession(tokenSource);

<SessionProvider session={session}>
  <!-- your components here -->
</SessionProvider>

// Or using Room.connect directly (lower-level)
const room = new Room();
await room.connect(wsUrl, token);

```

---

**Swift**:

```swift
// Using Session API (recommended)
import LiveKitComponents

let tokenSource = LiteralTokenSource(serverUrl: wsURL, participantToken: token)
let session = Session(tokenSource: tokenSource)

// Or using Room.connect directly (lower-level)
let room = Room()
try await room.connect(url: wsURL, token: token)

```

---

**Android**:

```kotlin
// Using Session API (recommended)
val tokenSource = remember {
    TokenSource.fromLiteral(serverUrl = wsURL, participantToken = token).cached()
}
val session = rememberSession(tokenSource = tokenSource)

// Or using Room.connect directly (lower-level)
val room = LiveKit.create(applicationContext)
room.connect(wsURL, token)

```

---

**React Native**:

```js
// Using Session API (recommended)
import { TokenSource } from 'livekit-client';
import { useSession, SessionProvider } from '@livekit/components-react';

const tokenSource = TokenSource.literal({ serverUrl: wsUrl, participantToken: token });
const session = useSession(tokenSource);

<SessionProvider session={session}>
  {/* your components here */}
</SessionProvider>

// Or using Room.connect directly (lower-level)
const room = new Room();
await room.connect(wsUrl, token);

```

---

**Flutter**:

```dart
// Using Session API (recommended)
import 'package:livekit_client/livekit_client.dart' as sdk;

final tokenSource = sdk.LiteralTokenSource(
  serverUrl: wsUrl,
  participantToken: token,
);
final session = sdk.Session.fromConfigurableTokenSource(tokenSource, const TokenRequestOptions());

// Or using Room.connect directly (lower-level)
final room = sdk.Room();
await room.connect(wsUrl, token);

```

---

**C++**:

```cpp
#include "livekit/livekit.h"

// 1. Initialize the SDK, required once per process.
livekit::initialize(livekit::LogLevel::Info);

// 2. Create the room.
livekit::Room room;

// 3. Connect to the room.
livekit::RoomOptions options;
const bool connected = room.connect(url, token, options);

```

---

**Unity**:

```cs
IEnumerator ConnectToRoom()
{
    var serverUrl = "<your LiveKit server URL>";
    var token = "<generate a token>";

    var room = new Room();
    var connect = room.Connect(serverUrl, token, new RoomOptions());

    yield return connect;
}

```

After successfully connecting, the `Room` object contains two key attributes:

- `localParticipant`:  An object that represents the current user.
- `remoteParticipants`: A map containing other participants in the room, keyed by their identity.

After a participant is connected, they can [publish](https://docs.livekit.io/transport/media/publish.md) and [subscribe](https://docs.livekit.io/transport/media/subscribe.md) to realtime media tracks, or [exchange data](https://docs.livekit.io/transport/data.md) with other participants.

LiveKit also emits a number of events on the `Room` object, such as when new participants join or tracks are published. For details, see [Handling Events](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md).

## Disconnect from a room

Call `Room.disconnect()` to leave the room. If you terminate the application without calling `disconnect()`, your participant disappears after 15 seconds.

> ℹ️ **Automatic disconnect**
> 
> On some platforms, including JavaScript and Swift, `Room.disconnect` is called automatically when the application exits.

### Automatic disconnection

Participants might get disconnected from a room due to server-initiated actions. This can happen if the room is closed using the [DeleteRoom](https://docs.livekit.io/intro/basics/rooms-participants-tracks/rooms.md#delete-a-room) API or if a participant is removed with the [RemoveParticipant](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#removeparticipant) API.

In such cases, a `Disconnected` event is emitted, providing a reason for the disconnection. Common [disconnection reasons](https://github.com/livekit/protocol/blob/main/protobufs/livekit_models.proto#L333) include:

- DUPLICATE_IDENTITY: Disconnected because another participant with the same identity joined the room.
- ROOM_DELETED: The room was closed via the `DeleteRoom` API.
- PARTICIPANT_REMOVED: Removed from the room using the `RemoveParticipant` API.
- JOIN_FAILURE: Failure to connect to the room, possibly due to network issues.
- ROOM_CLOSED: The room was closed because all [participants](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#types-of-participants) left.

## Connection reliability

LiveKit enables reliable connectivity in a wide variety of network conditions. It tries the following WebRTC connection types in descending order:

1. ICE over UDP: ideal connection type, used in majority of conditions
2. TURN with UDP (3478): used when ICE/UDP is unreachable
3. ICE over TCP: used when network disallows UDP (i.e. over VPN or corporate firewalls)
4. TURN with TLS: used when firewall only allows outbound TLS connections

**Cloud**:

LiveKit Cloud supports all of the above connection types. TURN servers with TLS are provided and maintained by LiveKit Cloud.

---

**Self-hosted**:

ICE over UDP and TCP works out of the box, while TURN requires additional configurations and your own SSL certificate.

### Network changes and reconnection

With WiFi and cellular networks, users might run into network changes that cause the connection to the server to be interrupted. This can include switching from WiFi to cellular or going through areas with poor connection.

When this happens, LiveKit attempts to resume the connection automatically. It reconnects to the signaling WebSocket and initiates an [ICE restart](https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API/Session_lifetime#ice_restart) for the WebRTC connection. This process usually results in minimal or no disruption for the user. However, if media delivery over the previous connection fails, users might notice a temporary pause in video, lasting a few seconds, until the new connection is established.

In scenarios where an ICE restart is not feasible or unsuccessful, LiveKit executes a full reconnection. Because full reconnections take more time and might be more disruptive, a `Reconnecting` event is triggered. This allows your application to respond, possibly by displaying a UI element, during the reconnection process.

This sequence executes as follows:

1. `ParticipantDisconnected` event is emitted for other participants in the room.
2. If there are tracks unpublished, a `LocalTrackUnpublished` event is emitted for them.
3. A `Reconnecting` event is emitted.
4. Performs a full reconnect.
5. A `Reconnected` event is emitted.
6. For everyone currently in the room, you receive a `ParticipantConnected` event.
7. Local tracks are republished, emitting `LocalTrackPublished` events.

A full reconnection sequence is identical to having everyone leave the room, then coming back (that is, rejoining the room).

To detect a dropped connection earlier, watch a participant's [connection quality](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md#connection-quality): a value of `Lost` surfaces before the `Reconnecting` or `Disconnected` events and signals that the peer connection between the client and the SFU has dropped.

## Additional resources

The following topics provide more information on LiveKit rooms and connections.

- **[Managing rooms](https://docs.livekit.io/intro/basics/rooms-participants-tracks/rooms.md)**: Learn how to manage rooms using a room service client.

- **[Managing participants](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md)**: Learn how to manage participants using a room service client.

- **[Room service API](https://docs.livekit.io/reference/other/roomservice-api.md)**: Learn how to manage rooms using the room service API.

---

#### Rooms, participants, & tracks

---

## Rooms, participants, and tracks overview

## Overview

Rooms, participants, and tracks are the fundamental building blocks of every LiveKit app.

- A **room** is a virtual space where realtime communication happens.
- **Participants** are the users, agents, or services that join rooms to communicate.
- **Tracks** are the media streams (audio, video, or data) that participants publish and subscribe to within a room.

Together, these concepts form the foundation of LiveKit's realtime communication model. Understanding how they work together helps you build effective apps that handle multiple users, manage media streams, and coordinate realtime interactions.

## Core concepts

LiveKit's architecture is built around three core concepts that work together to enable realtime communication:

| Concept | Description | Key capabilities |
| --- | --- | --- |
| **Rooms** | Virtual spaces where participants connect and communicate. Each room has a unique name and can be configured with settings like maximum participants and empty timeout. | Create, list, and delete rooms. |
| **Participants** | The entities that join rooms — users from frontend apps, AI agents, SIP callers, or any service that connects to LiveKit. Each participant has an identity and can publish and subscribe to tracks. | List, remove, and mute participants. |
| **Tracks** | Media streams that participants publish and subscribe to. LiveKit supports audio tracks, video tracks, and data tracks. Participants can publish multiple tracks simultaneously. | Publish camera, microphone, and screen share tracks. |

Use [webhooks and events](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md) to monitor and respond to changes in rooms, participants, and tracks.

## In this section

Learn how to manage rooms, participants, and tracks in your application:

- **[Room management](https://docs.livekit.io/intro/basics/rooms-participants-tracks/rooms.md)**: Create, list, and delete rooms from your backend server.

- **[Participant management](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md)**: List, remove, and mute participants from your backend server.

- **[Track management](https://docs.livekit.io/intro/basics/rooms-participants-tracks/tracks.md)**: Understand tracks and track publications in LiveKit applications.

- **[Webhooks & events](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md)**: Configure webhooks and handle events to monitor and respond to changes in rooms, participants, and tracks.
