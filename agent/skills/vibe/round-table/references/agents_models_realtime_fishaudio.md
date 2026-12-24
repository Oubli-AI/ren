LiveKit docs › Build Agents › Models › Realtime › Fish Audio Realtime

---

# Fish Audio Realtime

> How to use the Fish Audio Realtime 1 Mini speech-to-speech model with LiveKit Agents.

## Overview

[Fish Audio](https://fish.audio/) Realtime 1 Mini is a speech-to-speech model. It listens to the user, detects the end of each turn, and replies in a Fish Audio voice, all over a single connection. Use Realtime 1 Mini as the realtime model in an `AgentSession`, without separate speech-to-text (STT), large language model (LLM), and text-to-speech (TTS) models.

Fish Audio realtime models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) and the [Fish Audio plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials instead of a separate Fish Audio API key, and LiveKit Cloud bills you for usage. Use the plugin instead if you want to manage your own billing.

## LiveKit Inference

Available in:
- [ ] Node.js
- [x] Python

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access Realtime 1 Mini without a separate Fish Audio API key. The model ID is `fishaudio/realtime-1-mini`.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Realtime 1 Mini | `fishaudio/realtime-1-mini` | Turn-based |  |

### Usage

Use the `RealtimeModel` class from the `inference` module to run Realtime 1 Mini through LiveKit Inference. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="fishaudio/realtime-1-mini"),
)

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly.

### Parameters

The following are the main parameters for configuring Realtime 1 Mini with LiveKit Inference. For a complete list, see the [API reference](https://docs.livekit.io/reference/python/livekit/agents/inference/realtime/index.html).

- **`model`** _(string)_: The model to use. Set to `fishaudio/realtime-1-mini`.

- **`voice`** _(string)_ (optional): Fish Audio voice ID, a 32-character ID from the [Fish Audio voice library](https://fish.audio/app/voice-library/). If you don't set a Fish Audio voice, the model uses Reese, a female American English voice.

- **`turn_detection`** _(SemanticVad | None)_ (optional): Configuration for turn detection. For details, see [Turn detection](#turn-detection).

- **`api_key`** _(string)_ (optional): LiveKit API key. Defaults to the `LIVEKIT_API_KEY` environment variable.

- **`api_secret`** _(string)_ (optional): LiveKit API secret. Defaults to the `LIVEKIT_API_SECRET` environment variable.

### String descriptors

As a shortcut, you can also pass the [model ID](#inference) directly to the `llm` argument in your `AgentSession`:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="fishaudio/realtime-1-mini",
)

```

## Plugin

Use the Fish Audio plugin to connect directly to Realtime 1 Mini with your own API key.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the Fish Audio plugin:

**Python**:

```shell
uv add "livekit-agents[fishaudio]~=1.9"

```

---

**Node.js**:

```shell
pnpm add "@livekit/agents-plugin-fishaudio@1.x"

```

### Authentication

The Fish Audio plugin requires a [Fish Audio API key](https://docs.fish.audio/developer-guide/getting-started/api-key). Classic keys include the `realtime:write` scope that the Realtime API needs. Scoped keys need that scope added. Set `FISH_API_KEY` as a variable in your `.env` file:

```shell
FISH_API_KEY=<your-fish-audio-api-key>

```

### Usage

Use the `RealtimeModel` class from the `fishaudio.realtime` module to run Realtime 1 Mini with the plugin. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import fishaudio

session = AgentSession(
    llm=fishaudio.realtime.RealtimeModel(model="realtime-1-mini"),
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';
import * as fishaudio from '@livekit/agents-plugin-fishaudio';

const session = new AgentSession({
  llm: new fishaudio.realtime.RealtimeModel({ model: 'realtime-1-mini' }),
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/fishaudio/realtime/index.html#livekit.plugins.fishaudio.realtime.RealtimeModel).

- **`model`** _("realtime-1-mini" | string)_ (optional) - Default: `realtime-1-mini`: ID of the Fish Audio realtime model to use.

- **`voice`** _(string)_ (optional): Fish Audio voice ID to reply with, a 32-character ID from the [Fish Audio voice library](https://fish.audio/app/voice-library/). Fish Audio ignores any other value, such as an OpenAI voice name. When not set, the agent speaks as Reese, a female American English voice.

- **`language`** _(string)_ (optional): Language for the session, as a BCP-47 tag such as `en`, `ja`, or `es-MX`. When not set, Fish Audio detects the language automatically.

- **`clock`** _("wall" | "input")_ (optional) - Default: `wall`: Controls how the plugin paces reply audio.

Valid values are:

- The `wall` value paces audio to wall-clock time. Use it for live sessions.
- The `input` value paces audio to the amount of input audio received. Use it only for tests that stream recorded audio continuously.

- **`input_transcription`** _(boolean)_ (optional) - Default: `True`: Controls whether the model transcribes the user's speech.

In Node.js, use `inputTranscription`.

- **`turn_detection`** _(SemanticVad | None)_ (optional): Configures how the model detects the end of the user's turn. By default, the model uses semantic turn detection. For details, see [Turn detection](#turn-detection).

In Node.js, use `turnDetection`.

## Turn detection

Realtime 1 Mini detects turns by default. To tune turn detection, pass a `SemanticVad` object to the `turn_detection` parameter of either `RealtimeModel` class. The model reads the `eagerness`, `create_response`, and `interrupt_response` properties and ignores the rest.

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import fishaudio
from openai.types.realtime.realtime_audio_input_turn_detection import SemanticVad

session = AgentSession(
    llm=fishaudio.realtime.RealtimeModel(
        turn_detection=SemanticVad(
            type="semantic_vad",
            eagerness="medium",
            create_response=True,
            interrupt_response=True,
        ),
    ),
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';
import * as fishaudio from '@livekit/agents-plugin-fishaudio';

const session = new AgentSession({
  llm: new fishaudio.realtime.RealtimeModel({
    turnDetection: {
      type: 'semantic_vad',
      eagerness: 'medium',
      create_response: true,
      interrupt_response: true,
    },
  }),
});

```

The `eagerness` property controls how soon the model replies after the user stops speaking. The `low` value waits longer, so the user can pause mid-sentence. The `auto` (default), `medium`, and `high` values reply as soon as the model decides the user has finished.

Setting the `interrupt_response` property to `False` stops Fish Audio from canceling a reply on the server when the user speaks. LiveKit Agents still interrupts the agent's playback. To make the agent uninterruptible, see [Interruption in realtime mode](https://docs.livekit.io/agents/logic/turns.md#interruption-in-realtime-mode).

Setting the `create_response` property to `False` stops the model from replying on its own, and LiveKit Agents decides when to reply. The model still detects turns and cancels its reply when the user speaks, unless you also set the `interrupt_response` property to `False`.

To use LiveKit turn detection instead, set the `turn_detection` parameter to `None`. In Node.js, set `turnDetection` to `null`. For an example, see [Realtime model usage](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-realtime) in the turn detector topic.

## Considerations

Keep the following in mind when you use Realtime 1 Mini:

- Fish Audio has evaluated Realtime 1 Mini on English conversations only.
- The plugin always requests audio replies, so you can't pair it with a separate TTS model in a [realtime hybrid architecture](https://docs.livekit.io/agents/models/realtime.md#separate-tts).
- You can't force a tool call. Fish Audio treats a `tool_choice` of `required` or a named function as `auto`. The plugin doesn't send `tool_choice` at all, including from `generate_reply()`.

## Additional resources

The following resources provide more information about using Realtime 1 Mini with LiveKit Agents.

- **[Fish Audio Realtime API docs](https://docs.fish.audio/api-reference/endpoint/websocket/realtime)**: Fish Audio's reference for the Realtime API.

- **[Fish Audio TTS](https://docs.livekit.io/agents/models/tts/fishaudio.md)**: Use Fish Audio voices in a voice pipeline.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Fish Audio Realtime.

---

This document was rendered at 2026-12-24T14:31:38.892Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/fishaudio.md](https://docs.livekit.io/agents/models/realtime/fishaudio.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).