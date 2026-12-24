
## Unity starter app

## Overview

The Unity voice agent starter app is a preconfigured Unity project, built with the [LiveKit Unity SDK](https://github.com/livekit/client-sdk-unity). It supports macOS, Windows, Linux, iOS, and Android.

To talk to an agent, the app needs a token to connect to a LiveKit room and dispatch an agent. The project is already configured to automatically connect to the same agent you can try on the [LiveKit homepage](https://www.livekit.com).

## Features

- Session management with audio setup
- Dialogue transcription log
- Token server support for quick development

## Get started

Clone the repository:

```shell
git clone https://github.com/livekit/client-sdk-unity.git

```

Open the project at `./Samples~/Agents` in Unity. Press play and talk to the agent.

## Source code

- **[Unity Voice Agent](https://github.com/livekit/client-sdk-unity/tree/main/Samples~/Agents)**: A cross-platform voice AI assistant app built with Unity.

---

### Building Frontends

---

## Building agent frontends

## Overview

This section covers the core concepts for building a production-ready agent frontend. Your frontend starts a session, authenticates, and then communicates with the agent through realtime media and data while tracking agent state to drive the UI.

## In this section

| Topic | What it covers | Role in the flow |
| --- | --- | --- |
| **[Session management](https://docs.livekit.io/frontends/build/sessions.md)** | Creating, starting, and ending agent sessions with the `Session` API. | Entry point. Orchestrates token fetching, room connection, and agent dispatch. |
| **[Authentication](https://docs.livekit.io/frontends/build/authentication.md)** | Generating and managing JWT tokens via `TokenSource` types (sandbox, endpoint, custom, literal). | Provides the credentials that sessions use to connect to a room and dispatch an agent. |
| **[Agent state](https://docs.livekit.io/frontends/build/agent-state.md)** | Reading agent lifecycle states (connecting, listening, thinking, speaking) and state getters. | Drives UI updates so your frontend reflects what the agent is doing at any moment. |
| **[Realtime media and data](https://docs.livekit.io/frontends/build/media-data.md)** | Audio, video, text streams, byte streams, state synchronization, and RPC. | The communication layer between your frontend and the agent during a session. |
| **[Virtual avatars](https://docs.livekit.io/frontends/build/virtual-avatars.md)** | Rendering a visual avatar driven by agent audio output. | Optional. Adds a visual presence to voice agents using a standard video track. |
