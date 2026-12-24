
## Best practices

## Use LiveKit components for lower-level features

You can create custom React components for your LiveKit app. For lower-level features (for example, mic toggle), however, LiveKit components are built using utility state handling hooks. LiveKit strongly recommends you use these instead of creating your own implementation because they manage React state handling and have been rigorously tested. Lower-level features include input device toggling, and audio and video tracks:

- [StartAudio](https://docs.livekit.io/reference/components/react/component/startaudio.md)
- [StartMediaButton](https://docs.livekit.io/reference/components/react/component/startmediabutton.md)
- [TrackToggle](https://docs.livekit.io/reference/components/react/component/tracktoggle.md)
- [TrackLoop](https://docs.livekit.io/reference/components/react/component/trackloop.md)

If you do create custom components, use the provided hooks for state. For example, to create a custom mic toggle button, use `useTrackToggle`:

```typescript
const { buttonProps, enabled } = useTrackToggle(props);
  return (
    <button ref={ref} {...buttonProps}>
      {(showIcon ?? true) && getSourceIcon(props.source, enabled)}
      {props.children}
    </button>
  );

```

## Using hooks for current state

LiveKit recommends using [hooks](https://docs.livekit.io/reference/components/react/concepts/building-blocks.md#hooks) to get the most current information about room state. For example, to get a list of active tracks or participants in a room:

- [useParticipants](https://docs.livekit.io/reference/components/react/hook/useparticipants.md)
- [useTracks](https://docs.livekit.io/reference/components/react/hook/usetracks.md)

## Updating props for the LiveKitRoom component

Updating props for the `LiveKitRoom` component should _not_ result in the component being repeatedly unmounted and remounted. This results in `Client initiated disconnect` errors and cause users to be repeatedly disconnected and reconnected to the room.

---

### Concepts

---

## Building blocks

## Components

Components are the basic building blocks of your LiveKit application, enriched with additional functionality and LiveKit state. Most components are simply a wrapper around a standard HTML element. This allows you to pass standard HTML attributes like `classNames` and `padding` directly to the underlying HTML element to style it exactly how you want.

### Prefabricated components

Prefabs use components under the hood and add additional features, styles, but also reasonable defaults. They are designed to be opinionated and aren't meant to be extended. Prefabs include the following:

- [VideoConference](https://docs.livekit.io/reference/components/react/component/videoconference.md): This component is the default setup of a classic LiveKit video conferencing app.
- [AudioConference](https://docs.livekit.io/reference/components/react/component/audioconference.md): This component is the default setup of a classic LiveKit audio conferencing app.
- [PreJoin](https://docs.livekit.io/reference/components/react/component/prejoin.md): The PreJoin prefab component is normally presented to the user before they enter a room.
- [ControlBar](https://docs.livekit.io/reference/components/react/component/controlbar.md): The ControlBar prefab component gives the user the basic user interface to control their media devices and leave the room.
- [Chat](https://docs.livekit.io/reference/components/react/component/chat.md): The Chat component adds a basic chat functionality to the LiveKit room. The messages are distributed to all participants in the room.

## Hooks

There are a wide range of React hooks that give you fine-grained control to build the app you want. Some hooks are foundational and are needed for almost every LiveKit app, while others are only needed if you want to build some custom components and go low-level.

The most important and frequently used hooks are the following:

- [useTracks](https://docs.livekit.io/reference/components/react/hook/usetracks.md): The useTracks hook returns an array of current tracks that can be looped, filtered, and processed.
- [useParticipants](https://docs.livekit.io/reference/components/react/hook/useparticipants.md): The useParticipants hook returns all participants (local and remote) of the current room.
- [useConnectionState](https://docs.livekit.io/reference/components/react/hook/useconnectionstate.md): The useConnectionState hook allows you to simply implement your own ConnectionState component.
