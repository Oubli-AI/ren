LiveKit docs › Build Agents › Partner spotlight › OpenAI › Realtime API

---

# OpenAI Realtime API

> How to use the OpenAI Realtime API with LiveKit Agents.

## Overview

The OpenAI Realtime API enables low-latency, multimodal interactions with realtime text, audio, image, and video features. OpenAI realtime models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) and the [OpenAI plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials instead of a separate OpenAI API key, and LiveKit Cloud bills you for usage. Use the plugin instead if you want to manage your own billing.

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access OpenAI realtime models without a separate OpenAI API key.

> ℹ️ **OpenAI hosted on Azure**
> 
> LiveKit Inference serves OpenAI realtime models from both OpenAI and Azure, and automatically uses the best available provider. To use a specific provider, set `provider` to `openai` or `azure`.

The following table lists the OpenAI realtime models available through LiveKit Inference.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | EU endpoint |
| ---------- | -------- | ------ |
| GPT Realtime 2.1 | `openai/gpt-realtime-2.1` | ✓ |
| GPT Realtime 2.1 mini | `openai/gpt-realtime-2.1-mini` | ✓ |

### Usage

Use the `RealtimeModel` class from the `inference` module to run OpenAI realtime models through LiveKit Inference. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="openai/gpt-realtime-2.1", voice="marin"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'openai/gpt-realtime-2.1', voice: 'marin' }),
});

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly. In Node.js, these parameters are `apiKey` and `apiSecret`.

### Parameters

The following are the main parameters for configuring OpenAI realtime models with LiveKit Inference. For a complete list, see the API reference for [Python](https://docs.livekit.io/reference/python/livekit/agents/inference/realtime/index.html) and [Node.js](https://docs.livekit.io/reference/agents-js/interfaces/agents.inference.RealtimeModelOptions.html).

- **`model`** _(string)_: The model to use. Must be an OpenAI model ID from the [models list](#inference), including the `openai/` prefix.

- **`provider`** _(string)_ (optional): Deprecated. Support for provider pinning ends on **March 1, 2027**. Omit `provider` to let LiveKit route requests and use fallback providers. See [provider pinning deprecation](https://docs.livekit.io/agents/models/inference.md#provider-pinning) for migration guidance.

- **`voice`** _(string)_ (optional) - Default: `'marin'`: Voice to use for speech generation. For a list of available voices, see [Voice options](https://developers.openai.com/docs/guides/realtime-conversations#voice-options).

- **`turn_detection`** _(TurnDetection | None)_ (optional): Configuration for turn detection. For more information, see [Turn detection](#turn-detection).

In Node.js, use `turnDetection`.

- **`modalities`** _(list[str])_ (optional): List of response modalities to use for the session. Set to `['text']` to use the model in text-only mode with a [separate TTS](#separate-tts).

- **`input_audio_transcription`** _(AudioTranscription | None)_ (optional): Configuration for transcribing user audio.

In Node.js, use `inputAudioTranscription`.

- **`tool_choice`** _(ToolChoice | None)_ (optional): Controls how the model uses tools, such as `auto`, `none`, or `required`.

In Node.js, use `toolChoice`.

- **`reasoning`** _(RealtimeReasoning | None)_ (optional): Reasoning configuration for reasoning-capable models, with no effect on models without reasoning support. Set the `effort` field to control how much the model reasons before responding.

- **`speed`** _(float)_ (optional) - Default: `1.0`: Speed of the model's spoken response, as a multiple of the original speed. Valid values are between `0.25` and `1.5`. The speed changes only between model turns, not during a response.

- **`input_audio_noise_reduction`** _(NoiseReductionType | NoiseReduction | None)_ (optional): Noise reduction for user audio before it reaches turn detection and the model. Set to `near_field` for close-talking microphones, such as headsets, or `far_field` for far-field microphones, such as laptop or conference room microphones.

In Node.js, use `inputAudioNoiseReduction`.

- **`api_key`** _(string)_ (optional): LiveKit API key. Defaults to the `LIVEKIT_API_KEY` environment variable.

In Node.js, use `apiKey`.

- **`api_secret`** _(string)_ (optional): LiveKit API secret. Defaults to the `LIVEKIT_API_SECRET` environment variable.

In Node.js, use `apiSecret`.

### Usage with separate TTS

To use an OpenAI realtime model through LiveKit Inference with a different [TTS instance](https://docs.livekit.io/agents/models/tts.md), set a text-only response modality and add a TTS instance to your `AgentSession`. This setup is a [realtime hybrid architecture](https://docs.livekit.io/agents/models/realtime.md#separate-tts).

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="openai/gpt-realtime-2.1", modalities=["text"]),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a", # Or other TTS instance of your choice
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'openai/gpt-realtime-2.1', modalities: ['text'] }),
  tts: 'fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a', // Or other TTS instance of your choice
});

```

### Azure

LiveKit Inference serves `openai/gpt-realtime` models from both OpenAI and Azure and selects between them for you. You don't configure Azure yourself. The `with_azure()` method and its `azure_deployment`, `entra_token`, and `api_version` arguments from the Azure plugin don't apply. In Node.js, the equivalents are `withAzure()`, `azureDeployment`, `entraToken`, and `apiVersion`.

Provider pinning is [deprecated](https://docs.livekit.io/agents/models/inference.md#provider-pinning), with support ending on March 1, 2027. Omit `provider` to keep automatic routing and fallback. If you require your own Azure deployment, use the [Azure OpenAI plugin](https://docs.livekit.io/agents/models/realtime/azure-openai.md#plugin).

### String descriptors

As a shortcut, you can also pass the [model ID](#inference) directly to the `llm` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="openai/gpt-realtime-2.1",
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
  llm: 'openai/gpt-realtime-2.1',
});

```

## Plugin

Use the OpenAI plugin to connect directly to the OpenAI Realtime API with your own API key.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the OpenAI plugin:

**Python**:

```shell
uv add "livekit-agents[openai]~=1.8"

```

---

**Node.js**:

```shell
pnpm add "@livekit/agents-plugin-openai@1.x"

```

### Authentication

The OpenAI plugin requires an [OpenAI API key](https://platform.openai.com/api-keys).

Set `OPENAI_API_KEY` in your `.env` file.

### Usage

Use the OpenAI Realtime API within an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import openai

session = AgentSession(
    llm=openai.realtime.RealtimeModel(voice="marin"),
)

```

---

**Node.js**:

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({ voice: "marin" }),
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the plugin reference links in the [Additional resources](#additional-resources) section.

- **`model`** _(str)_ (optional) - Default: `'gpt-realtime'`: ID of the Realtime model to use. For a list of available models, see the [Models](https://developers.openai.com/docs/models).

- **`voice`** _(str)_ (optional) - Default: `'marin'`: Voice to use for speech generation. For a list of available voices, see [Voice options](https://developers.openai.com/docs/guides/realtime-conversations#voice-options).

- **`turn_detection`** _(TurnDetection | None)_ (optional): Configuration for turn detection, see the section on [Turn detection](#turn-detection) for more information.

- **`modalities`** _(list[str])_ (optional) - Default: `['text', 'audio']`: List of response modalities to use for the session. Set to `['text']` to use the model in text-only mode with a [separate TTS plugin](#plugin-separate-tts).

- **`reasoning`** _(RealtimeReasoning | None)_ (optional) - Default: `None`: Reasoning configuration for reasoning-capable models, with no effect on models without reasoning support. Set the `effort` field to control how much the model reasons before responding. In Python you can also pass `reasoning` to `update_options()` to change it mid-session.

- **`speed`** _(float)_ (optional) - Default: `1.0`: Speed of the model's spoken response, as a multiple of the original speed. Valid values are between `0.25` and `1.5`. The speed changes only between model turns, not during a response.

- **`input_audio_noise_reduction`** _(NoiseReductionType | NoiseReduction | None)_ (optional): Noise reduction for user audio before it reaches turn detection and the model. Set to `near_field` for close-talking microphones, such as headsets, or `far_field` for far-field microphones, such as laptop or conference room microphones.

In Node.js, use `inputAudioNoiseReduction`.

### Video input

Available in:
- [ ] Node.js
- [x] Python

The OpenAI Realtime API supports live video input. When enabled, the agent receives frames from the user's camera or screen share and sends each frame to the model as an image message.

Video input requires the OpenAI plugin. LiveKit Inference doesn't support image or video input for realtime models.

To enable video, set `video_input=True` in your `RoomOptions`:

** Filename: `agent.py`**

```python
class VideoAssistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant with live video input from your user.",
            llm=openai.realtime.RealtimeModel(voice="marin"),
        )

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    session = AgentSession()

    await session.start(
        agent=VideoAssistant(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            video_input=True,
        ),
    )

```

** Filename: `Required imports`**

```python
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    room_io,
)
from livekit.plugins import openai

```

By default, the agent samples one frame per second while the user speaks and one frame every three seconds otherwise. To control the frame rate, pass a [`video_sampler`](https://docs.livekit.io/agents/logic/sessions.md#video_sampler) to the `AgentSession`.

For more details on video input configuration, see [Live video input](https://docs.livekit.io/agents/multimodality/vision/video.md#live-video-input).

### Usage with separate TTS

To use the OpenAI Realtime API with a different [TTS instance](https://docs.livekit.io/agents/models/tts.md), configure it with a text-only response modality and include a TTS instance in your `AgentSession` configuration. This configuration allows you to gain the benefits of realtime speech comprehension while maintaining complete control over the speech output.

**Python**:

```python
session = AgentSession(
    llm=openai.realtime.RealtimeModel(modalities=["text"]),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a" # Or other TTS instance of your choice
)

```

---

**Node.js**:

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({ 
      modalities: ["text"]
   }),
   tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a", // Or other TTS instance of your choice
});

```

### Loading conversation history

If you load conversation history into the model, it might respond with text output even if configured for audio response. To work around this issue, use the model [with a separate TTS instance](#plugin-separate-tts) and text-only response modality. You can use the [Azure OpenAI TTS plugin](https://docs.livekit.io/agents/models/tts/azure-openai.md) to continue using the same voices supported by the Realtime API.

For additional workaround options, see the OpenAI [thread](https://community.openai.com/t/trouble-loading-previous-messages-with-realtime-api) on this topic.

## Turn detection

OpenAI's Realtime API includes [voice activity detection (VAD)](https://developers.openai.com/docs/guides/realtime-vad) to automatically detect when a user has started or stopped speaking. This feature is enabled by default.

There are two modes for VAD:

- **Semantic VAD** (default): Uses a semantic classifier to detect when the user has finished speaking based on their words.
- **Server VAD**: Uses periods of silence to automatically chunk the audio.

### Semantic VAD

Semantic VAD is the default mode. It uses a classifier to determine when the user is done speaking based on their words. This mode is less likely to interrupt users mid-sentence or chunk transcripts prematurely.

**LiveKit Inference**:

** Filename: `agent.py`**

```python
from livekit.agents import AgentSession, inference
from openai.types.realtime.realtime_audio_input_turn_detection import SemanticVad

session = AgentSession(
    llm=inference.RealtimeModel(
        model="openai/gpt-realtime-2.1",
        turn_detection=SemanticVad(
            type="semantic_vad",
            eagerness="medium",
            create_response=True,
            interrupt_response=True,
        ),
    ),
)

```

** Filename: `agent.ts`**

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({
    model: 'openai/gpt-realtime-2.1',
    turnDetection: {
      type: 'semantic_vad',
      eagerness: 'medium',
      create_response: true,
      interrupt_response: true,
    },
  }),
});

```

---

**Plugin**:

** Filename: `agent.py`**

```python
from livekit.plugins.openai import realtime
from openai.types.beta.realtime.session import TurnDetection

session = AgentSession(
    llm=realtime.RealtimeModel(
        turn_detection=TurnDetection(
            type="semantic_vad",
            eagerness="medium",
            create_response=True,
            interrupt_response=True,
        )
    ),
)

```

** Filename: `agent.ts`**

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({
      turnDetection: {
         type: 'semantic_vad',
         eagerness: 'medium',
         create_response: true,
         interrupt_response: true,
      },
   }),
});

```

The `eagerness` property controls how quickly the model responds:

- `auto` (default) - Equivalent to `medium`.
- `low` - Lets users take their time speaking.
- `high` - Chunks audio as soon as possible.
- `medium` - Balanced approach.

For more information about turn detection in general, see the [Turn detection guide](https://docs.livekit.io/agents/logic/turns.md).

### Server VAD

Server VAD can be configured with the following properties:

**LiveKit Inference**:

** Filename: `agent.py`**

```python
from livekit.agents import AgentSession, inference
from openai.types.realtime.realtime_audio_input_turn_detection import ServerVad

session = AgentSession(
    llm=inference.RealtimeModel(
        model="openai/gpt-realtime-2.1",
        turn_detection=ServerVad(
            type="server_vad",
            threshold=0.5,
            prefix_padding_ms=300,
            silence_duration_ms=500,
            create_response=True,
            interrupt_response=True,
        ),
    ),
)

```

** Filename: `agent.ts`**

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({
    model: 'openai/gpt-realtime-2.1',
    turnDetection: {
      type: 'server_vad',
      threshold: 0.5,
      prefix_padding_ms: 300,
      silence_duration_ms: 500,
      create_response: true,
      interrupt_response: true,
    },
  }),
});

```

---

**Plugin**:

** Filename: `agent.py`**

```python
from livekit.plugins.openai import realtime
from openai.types.beta.realtime.session import TurnDetection

session = AgentSession(
    llm=realtime.RealtimeModel(
        turn_detection=TurnDetection(
            type="server_vad",
            threshold=0.5,
            prefix_padding_ms=300,
            silence_duration_ms=500,
            create_response=True,
            interrupt_response=True,
        )
    ),
)

```

** Filename: `agent.ts`**

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({
      turnDetection: {
         type: 'server_vad',
         threshold: 0.5,
         prefix_padding_ms: 300,
         silence_duration_ms: 500,
         create_response: true,
         interrupt_response: true,
      },
   }),
});

```

- `threshold`: Higher values require louder audio to activate, better for noisy environments.
- `prefix_padding_ms`: Amount of audio to include before detected speech.
- `silence_duration_ms`: Duration of silence to detect speech stop (shorter = faster turn detection).

## Additional resources

The following resources provide more information about using OpenAI with LiveKit Agents.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Build a simple realtime model voice assistant using the OpenAI Realtime API in less than 10 minutes.

- **[OpenAI docs](https://developers.openai.com/docs/guides/realtime)**: OpenAI Realtime API documentation.

- **[OpenAI ecosystem overview](https://docs.livekit.io/agents/integrations/openai.md)**: Overview of the entire OpenAI and LiveKit Agents integration.

---

This document was rendered at 2026-12-24T14:31:39.139Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/openai.md](https://docs.livekit.io/agents/models/realtime/openai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).