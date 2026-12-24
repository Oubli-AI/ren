LiveKit docs › Build Agents › Models › Virtual avatar › Spatius

---

# Spatius virtual avatar integration guide

> How to use the Spatius virtual avatar plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

[Spatius](https://www.spatius.ai/?utm_source=livekit) provides realtime avatars that render on the client using 3D Gaussian splatting. You can use the open source Spatius integration for LiveKit Agents to add virtual avatars to your voice AI app.

[Video: Avatar: Nadia](https://static.livekit.io/video/docs-avatar-demos/demo-spatius-expressive.mp4)

Unlike other avatar providers, Spatius renders on the client instead of publishing conventional avatar video. As a result, it can't preview in the [Agent Console](https://docs.livekit.io/testing/agent-console.md) or the LiveKit Playground, and your frontend must use the Spatius client SDK to display the avatar. See [Client-side rendering](#client-side-rendering) for details.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[spatius]~=1.8"

```

### Authentication

The Spatius plugin requires an API key and an app ID, both created in [Spatius Studio](https://app.spatius.ai/apps?utm_source=livekit). The API key is a server-side secret. Keep it on your backend and never expose it in client code.

Set the following in your `.env` file:

```shell
SPATIUS_API_KEY=<your-spatius-api-key>
SPATIUS_APP_ID=<your-spatius-app-id>

```

By default, the plugin resolves an ingress region through the Spatius bootstrap API. If resolution fails, it reuses the last region it resolved in the same process, or `us-west` if it hasn't resolved one yet. To pin a specific region instead, set `SPATIUS_REGION` in your `.env` file.

### Avatar setup

The Spatius plugin requires an avatar ID, which selects the avatar character to load. Browse the available avatars in the [Avatar Library](https://app.spatius.ai/avatars/library?utm_source=livekit) and copy an avatar ID.

Set the ID as the `SPATIUS_AVATAR_ID` environment variable or pass it to the `AvatarSession` as the `avatar_id` parameter.

### Usage

Use the Spatius plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import spatius

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = spatius.AvatarSession(
        avatar_id="...",  # ID of the Spatius avatar to use. See "Avatar setup" for details.
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    # Start your agent session with the user
    await session.start(
        # ... room, agent, room_options, etc....
    )

```

To render the avatar for your users, integrate the Spatius client SDK in your frontend.

> ℹ️ **Check your TTS sample rate**
> 
> The plugin sends Ogg Opus by default, which supports five sample rates. If your TTS runs at another rate, the avatar session raises a `SpatiusException` on start. See [Audio format](#audio-format).

### Client-side rendering

Spatius renders the avatar on the client rather than sending conventional server-rendered video. The avatar joins the room as a separate participant, but its video track carries motion data in otherwise black frames. A standard video renderer displays a black screen, so your frontend must use the Spatius client SDK and its LiveKit adapter to decode the track and render the avatar.

Because the [Agent Console](https://docs.livekit.io/testing/agent-console.md) and the LiveKit Playground use a standard video renderer, they show a black frame instead of the avatar. Use a frontend that integrates the Spatius client SDK to see the avatar.

For a working implementation, see the Spatius [client integration guide](https://docs.spatius.ai/livekit-agents/client?utm_source=livekit) and the [reference frontend](https://github.com/spatius-ai/spatius-avatar-demo/tree/main/platform-integrations/livekit-agents-demo/livekit-agents-reference-demo).

### Audio format

The plugin sends Ogg Opus to Spatius by default, which uses less bandwidth and adds less latency than raw PCM.

Ogg Opus encodes only at `8000`, `12000`, `16000`, `24000`, or `48000` Hz. Because `sample_rate` defaults to your TTS sample rate, a TTS running at another rate raises a `SpatiusException` when the avatar session starts. Rime defaults to `22050` Hz and Resemble to `44100` Hz, so either one hits this. To resolve the error, choose one of the following:

- Pin `sample_rate` to one of the five supported rates.
- Send raw PCM, which accepts any rate, with `audio_format=spatius.AudioFormat.PCM_S16LE` or `SPATIUS_AUDIO_FORMAT=pcm_s16le`.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/spatius/index.html#livekit.plugins.spatius.AvatarSession) for a complete list of all available parameters.

- **`avatar_id`** _(string)_ (optional) - Environment: `SPATIUS_AVATAR_ID`: ID of the Spatius avatar to use. Required if the environment variable isn't set. See [Avatar setup](#avatar-setup) for details.

- **`region`** _(string)_ (optional) - Default: `auto` - Environment: `SPATIUS_REGION`: Spatius region to connect to. The `auto` value resolves a region through the Spatius bootstrap API. On failure it reuses the last region resolved in the same process, or `us-west` if there isn't one. Pass a concrete region such as `us-west` to pin one.

- **`audio_format`** _(AudioFormat | str)_ (optional) - Default: `spatius.AudioFormat.OGG_OPUS` - Environment: `SPATIUS_AUDIO_FORMAT`: Audio format sent to Spatius. Use `spatius.AudioFormat.OGG_OPUS` for Ogg Opus, which lowers bandwidth and latency on the hop to Spatius, or `spatius.AudioFormat.PCM_S16LE` for raw 16-bit PCM. The environment variable takes the underlying values `ogg_opus` and `pcm_s16le`.

- **`sample_rate`** _(int)_ (optional): Audio sample rate in Hz. Defaults to the TTS sample rate, or `24000` when the plugin can't detect it. Ogg Opus accepts only five specific rates. See [Audio format](#audio-format).

- **`opus_frame_duration_ms`** _(int)_ (optional) - Default: `20`: Opus frame duration in milliseconds. Accepts `10`, `20`, `40`, or `60`. Applies in Ogg Opus mode only.

- **`opus_application`** _(string)_ (optional) - Default: `audio`: Opus encoder mode. Accepts `audio`, `voip`, or `restricted_lowdelay`. Applies in Ogg Opus mode only.

- **`extra_params`** _(dict[str, str])_ (optional): Additional session options forwarded verbatim to Spatius during the WebSocket handshake. Both keys and values must be strings. Spatius defines the supported keys, so check their [documentation](https://docs.spatius.ai/livekit-agents/server?utm_source=livekit) for what you can pass.

## Additional resources

The following resources provide more information about using Spatius with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-spatius/)**: The `livekit-plugins-spatius` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/spatius)**: Reference for the Spatius avatar plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-spatius)**: View the source or contribute to the LiveKit Spatius avatar plugin.

- **[Spatius docs](https://docs.spatius.ai/?utm_source=livekit)**: Spatius's full documentation site.

- **[Client integration guide](https://docs.spatius.ai/livekit-agents/client?utm_source=livekit)**: Render the Spatius avatar in your frontend.

---

This document was rendered at 2026-12-24T14:31:36.965Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/avatar/plugins/spatius.md](https://docs.livekit.io/agents/models/avatar/plugins/spatius.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).