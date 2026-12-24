
## Samples

See our sample apps for some examples of usage of the Android Components SDK:

- [Meet Example App](https://github.com/livekit-examples/android-components-meet): A simple teleconferencing app that connects to a LiveKit server.
- [Livestreaming Example App](https://github.com/livekit-examples/android-livestream): A fleshed out livestreaming experience that allows a user to broadcast to viewers as well as let them join the stream as a host.

---

### Concepts

---

## Building Blocks

## Components

Components are the basic building blocks of your LiveKit application, enriched with additional functionality and LiveKit state.

### Scopes

Scopes help manage the LiveKit state as well as providing a CompositionLocal for simplifying passing data down into your composables.

- [RoomScope](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.local/-room-scope.html): This scope is the basis for using LiveKit within composables.
- [ParticipantScope](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.local/-participant-scope.html): This scope provides a CompositionLocal for a participant.

### UI Composables

This library provides UI composables that will form the basis for your LiveKit application.

- [VideoTrackView](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.ui/-video-track-view.html): Displays a video track.
- [CameraPreview](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.ui/-camera-preview.html): Provides a preview of the camera to be used prior to connecting to LiveKit.

## State Handling

We provide a wide range of `remember` functions that make state management easier. Some hooks are foundational and are needed for almost every live app, while others are only needed if you want to build some custom components and go low-level.

Often used and important hooks are:

- [rememberTracks](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.state/remember-tracks.html): The rememberTracks state returns an array of current tracks that can be looped, filtered, and processed.
- [rememberParticipants](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.state/remember-participants.html): The rememberParticipants state returns all participants (local and remote) of the current room.
- [rememberTrackMuted](https://docs.livekit.io/reference/components-android/livekit-compose-components/io.livekit.android.compose.state/remember-track-muted.html): The rememberTrackMuted state allows you to simply implement your own muted indicator.

Additionally, LiveKit class members marked with the `@FlowObservable` can be observed and converted into Compose State with the `io.livekit.android.util.flow` utility function.

> 💡 **Tip**
> 
> Avoid using class member values directly, as that may result in Compose not updating when the values change.

```kotlin
// Avoid!
// val roomName = room.name

// Instead, use its flow and collect as state.
val roomName by room::name.flow.collectAsState()

```
