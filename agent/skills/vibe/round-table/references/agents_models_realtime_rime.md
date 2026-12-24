LiveKit docs › Build Agents › Models › Realtime › Rime Prism

---

# Rime Prism

> How to use the Rime Prism speech-to-speech model with LiveKit Agents.

## Overview

[Prism](https://docs.rime.ai/docs/prism) is a speech-to-speech model from Rime. It supports tool calls, task handoffs, and interruptions through the standard LiveKit [realtime model](https://docs.livekit.io/agents/models/realtime.md) interface.

Prism is available through [LiveKit Inference](#inference) and the [Rime plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials and LiveKit Cloud bills you for usage. Use the plugin to bring your own Rime API key.

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access Prism without a separate Rime API key. The model ID is `rime/prism`.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Prism | `rime/prism` | Turn-based |  |

### Usage

Use the `RealtimeModel` class from the `inference` module to run Prism through LiveKit Inference. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="rime/prism"),
)

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly.

### Parameters

The following are the main parameters for configuring Prism with LiveKit Inference. For a complete list, see the [API reference](https://docs.livekit.io/reference/python/livekit/agents/inference/realtime/index.html).

- **`model`** _(string)_: The model to use. Set to `rime/prism`.

- **`voice`** _(string)_ (optional): Voice for speech output, such as `astra`.

- **`api_key`** _(string)_ (optional): LiveKit API key. Defaults to the `LIVEKIT_API_KEY` environment variable.

- **`api_secret`** _(string)_ (optional): LiveKit API secret. Defaults to the `LIVEKIT_API_SECRET` environment variable.

## Plugin

Use the Rime plugin to connect directly to Prism with your own API key.

Available in:
- [ ] Node.js
- [x] Python

### Installation

Install the plugin with the `realtime` extra. It requires Python 3.11 or later.

```shell
uv add "livekit-plugins-rime[realtime]"

```

### Authentication

Set `RIME_API_KEY` in your `.env` file. Get a key from the [Rime dashboard](https://app.rime.ai/).

### Usage

Pass the model to `AgentSession` as the `llm`. You can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import rime
from rimelabs_sdk.realtime import TurnDetection

session = AgentSession(
    llm=rime.realtime.RealtimeModel(
        turn_detection=TurnDetection(eagerness="low"),
    ),
)

```

Create one model per `AgentSession`.

### Parameters

This section describes some of the available parameters.

- **`voice`** _(string)_ (optional): Voice for speech output. Defaults to the deployment's default voice.

- **`turn_detection`** _(TurnDetection)_ (optional): Server turn detection settings. `eagerness` controls how readily Prism ends a turn: `low`, `medium`, `high`, or `auto`. `end_of_turn_timeout_ms` sets the silence limit, from 1000 to 10000 milliseconds. Unset fields use the server defaults.

- **`playback`** _(Literal['auto', 'estimated', 'discard'])_ (optional) - Default: `auto`: How the plugin reports playback completion: `auto`, `estimated`, or `discard`. `discard` drops audio and keeps text and tools, which is useful for tests. See [Playback](#playback).

- **`context_mode`** _(Literal['strict', 'shared'])_ (optional) - Default: `shared`: How chat context updates apply. `shared` keeps one conversation across agent and task handoffs and preserves omitted items. `strict` replaces provider history with the updated context.

- **`tool_fillers`** _(Mapping[str, PrismFiller])_ (optional): Filler speech per tool name while a tool runs. For example, `{"lookup": PrismFiller(type="text", text="Checking your order.")}`.

- **`endpoint`** _(string)_ (optional) - Default: `wss://prism.api.rime.ai/v1/realtime`: Endpoint URL for a custom deployment.

### Playback

With `playback="auto"`, wrap the audio output to report measured playback. Otherwise, the plugin uses Prism's estimates. Install the wrapper with `model.wrap_audio_output()` in `on_enter`, before the first reply.

## Considerations

Prism has some differences from other realtime models:

- **Server turn detection only.** You can't turn off Prism's turn detection. Tune it with [`turn_detection`](#plugin-parameters).
- **Audio output only.** Prism can't generate text-only responses, so you can't pair it with a [TTS plugin](https://docs.livekit.io/agents/models/tts.md) in a [realtime hybrid](https://docs.livekit.io/agents/models/realtime.md#separate-tts) setup.
- **No required tool choice.** `tool_choice` supports `auto` and `none` only.
- **Text history only.** Imported context supports text messages and completed tool calls. Images and video aren't supported.
- **No session resumption.** The plugin doesn't reconnect a dropped session. Use a [fallback adapter](https://docs.livekit.io/agents/logic/fallback-strategies.md) to recover.

## Additional resources

The following resources provide more information about using Prism with LiveKit Agents.

- **[Rime Prism docs](https://docs.rime.ai/docs/prism)**: Rime Prism documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Prism.

- **[Rime TTS plugin](https://docs.livekit.io/agents/models/tts/rime.md)**: Use Rime for text-to-speech.

---

This document was rendered at 2026-12-24T14:31:39.203Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/rime.md](https://docs.livekit.io/agents/models/realtime/rime.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).