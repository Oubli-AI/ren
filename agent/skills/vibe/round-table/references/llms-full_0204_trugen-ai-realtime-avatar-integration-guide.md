
## TruGen.AI realtime avatar integration guide

Available in:
- [x] Node.js
- [x] Python

## Overview

TruGen enables developers and enterprises to build realtime AI video applications that support low-latency, bidirectional audio and video interactions between users and AI agents. You can use the open source TruGen integration for LiveKit Agents to add realtime avatars to your voice AI app.

[Video: Avatar: Chloe](https://static.livekit.io/video/docs-avatar-demos/demo-trugen-expressive.mp4)

### Installation

**Python**:

```shell
uv add "livekit-agents[trugen]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-trugen

```

### Authentication

The TruGen.AI plugin requires a TruGen API key.

Set `TRUGEN_API_KEY` in your `.env` file.

### Usage

Use the plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import trugen

server = AgentServer()

@server.rtc_session()
async def my_agent(ctx: agents.JobContext):
   session = AgentSession(
      # ... stt, llm, tts, etc.
   )

   avatar = trugen.AvatarSession(
      avatar_id="...",  # ID of the TruGen stock avatar to use
   )

   # Start the avatar and wait for it to join
   await avatar.start(session, room=ctx.room)

   # Start your agent session with the user
   await session.start(
      # ... room, agent, room_options, etc....
   )

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as trugen from '@livekit/agents-plugin-trugen';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new trugen.AvatarSession({
   avatarId: '...',  // ID of the TruGen stock avatar to use
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start({
   // ... room, agent, room_options, etc.
});

```

Preview the avatar in the [Agent Console](https://docs.livekit.io/testing/agent-console.md) or a frontend [starter app](https://docs.livekit.io/agents/start/frontend.md#starter-apps) that you build.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/trugen/index.html#livekit.plugins.trugen.AvatarSession) for a complete list of all available parameters.

- **`avatar_id`** _(string)_ (optional): ID of the TruGen stock avatar to use. Set this explicitly or the plugin falls back to a built-in default avatar that can change between releases.

- **`avatar_participant_identity`** _(string)_ (optional) - Default: `trugen-avatar`: The identity of the participant to use for the avatar.

- **`avatar_participant_name`** _(string)_ (optional) - Default: `Trugen Avatar`: The name of the participant to use for the avatar.

## Additional resources

The following resources provide more information about using TruGen.AI realtime avatars with LiveKit Agents.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: A virtual workbench to test your avatar agent.

- **[Frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps)**: Ready-to-use frontend apps with avatar support.

---

### Partner spotlight

#### OpenAI

---

## OpenAI and LiveKit

- **[Try LiveKit.fm](https://livekit.fm/)**: Chat with OpenAI's latest models in a LiveKit demo inspired by OpenAI.fm

## OpenAI ecosystem support

[OpenAI](https://openai.com/) provides some of the most powerful AI models and services today, which integrate into LiveKit Agents in the following ways:

- **GPT-Live**: A full-duplex voice model that listens and speaks at the same time. It's available through [LiveKit Inference](https://docs.livekit.io/agents/models/realtime/gpt-live.md#inference) and the [OpenAI plugin](https://docs.livekit.io/agents/models/realtime/gpt-live.md#plugin).
- **Realtime API**: A turn-based speech-to-speech realtime model with live video input.
- **GPT 4.1, GPT 5, GPT 4o, and more**: Smart and creative models for voice AI.
- **STT models**: Realtime transcription with `gpt-realtime-whisper`, plus `gpt-4o-transcribe` and `whisper-1`.
- **TTS models**: Use OpenAI's latest `gpt-4o-mini-tts` to generate lifelike speech in a voice pipeline.

OpenAI LLM and realtime models are available in LiveKit Inference with billing and integration handled automatically. The OpenAI plugin for LiveKit Agents provides support for the full [OpenAI developer platform](https://developers.openai.com/) as well as [Azure OpenAI Service](https://learn.microsoft.com/en-us/azure/ai-services/openai/overview).

## Getting started

Use the following guide to speak to your own OpenAI-powered voice AI agent in less than 10 minutes.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Build your first voice AI app with OpenAI GPT Realtime or GPT-Live.

## LiveKit Agents overview

LiveKit Agents is an open source framework for building realtime AI apps in Python and Node.js. It supports complex voice AI [workflows](https://docs.livekit.io/agents/logic/workflows.md) with multiple agents and discrete processing steps, and includes built-in load balancing.

LiveKit provides SIP support for [telephony integration](https://docs.livekit.io/agents/start/telephony.md) and full-featured [frontend SDKs](https://docs.livekit.io/agents/start/frontend.md) in multiple languages. It uses [WebRTC](https://docs.livekit.io/intro.md#what-is-webrtc) transport for end-user devices, enabling high-quality, low-latency realtime experiences. To learn more, see [LiveKit Agents](https://docs.livekit.io/agents.md).

## Realtime API

LiveKit Agents serves as a bridge between your frontend (connected over WebRTC) and the OpenAI Realtime API (connected over WebSockets). LiveKit automatically converts Realtime API audio response buffers to WebRTC audio streams synchronized with text, and handles business logic like interruption handling automatically. You can add your own logic within your agent, and use LiveKit features for realtime state and data to coordinate with your frontend.

Additional benefits of LiveKit Agents for the Realtime API include:

- **Noise cancellation**: One line of code to remove background noise and speakers from your input audio.
- **Telephony**: Inbound and outbound calling using SIP trunks.
- **Interruption handling**: Automatically handles context truncation on interruption.
- **Transcription sync**: Realtime API text output is synced to audio playback automatically.

```mermaid
graph LR
client[App/Phone] <==LiveKit WebRTC==> agents[Agent]
agents <==WebSocket==> rtapi[Realtime API]

client <-.Realtime voice.-> agents
agents -.Synced text.-> client
agents <-.Forwarded tools.-> client

agents <-."Voice buffer".-> rtapi
rtapi -."Transcriptions".-> agents
rtapi <-."Tool calls".-> agents
```

- **[Realtime API quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Use the Voice AI quickstart with the Realtime API to get up and running in less than 10 minutes.

- **[Web and mobile frontends](https://docs.livekit.io/agents/start/frontend.md)**: Put your agent in your pocket with a custom web or mobile app.

- **[Telephony integration](https://docs.livekit.io/agents/start/telephony.md)**: Your agent can place and receive calls with LiveKit's SIP integration.

- **[Building voice agents](https://docs.livekit.io/agents/build.md)**: Comprehensive documentation to build advanced voice AI apps with LiveKit.

- **[Recipes](https://docs.livekit.io/reference/recipes.md)**: Get inspired by LiveKit's collection of recipes and example apps.

## LiveKit Inference

Use the following code to use an OpenAI LLM in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="openai/chat-latest",
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "openai/chat-latest",
});

```

Use the following code to use an OpenAI realtime model in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="openai/gpt-realtime-2.1"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.RealtimeModel({ model: "openai/gpt-realtime-2.1" }),
});

```

Use the following code to use GPT-Live in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.DuplexModel(model="openai/gpt-live-1"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.DuplexModel({ model: "openai/gpt-live-1" }),
});

```

For more information, see the following topics:

- **[OpenAI in LiveKit Inference](https://docs.livekit.io/agents/models/llm/openai.md)**: Using OpenAI models with LiveKit Inference.

- **[OpenAI realtime models](https://docs.livekit.io/agents/models/realtime/openai.md)**: Using OpenAI realtime models with LiveKit Inference.

- **[OpenAI GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md#inference)**: Using GPT-Live with LiveKit Inference.

## OpenAI integration guides

The following links provide more information on each available OpenAI component in LiveKit Agents.

- **[GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md)**: GPT-Live full-duplex voice model, through LiveKit Inference or the OpenAI plugin.

- **[Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md)**: OpenAI Realtime API, through LiveKit Inference or the OpenAI plugin.

- **[OpenAI Models](https://docs.livekit.io/agents/models/llm/openai.md)**: OpenAI LLMs such as `gpt-4o` and `o1-mini`, through LiveKit Inference or the OpenAI plugin.

- **[OpenAI STT](https://docs.livekit.io/agents/models/stt/openai.md)**: LiveKit Agents plugin for `gpt-realtime-whisper`, `gpt-4o-transcribe`, and other OpenAI STT models.

- **[OpenAI TTS](https://docs.livekit.io/agents/models/tts/openai.md)**: LiveKit Agents plugin for `tts-1`, `gpt-4o-mini-tts`, and other OpenAI TTS models.
