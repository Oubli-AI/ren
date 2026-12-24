LiveKit docs › Build Agents › Partner spotlight › Google › Gemini Live API

---

# Gemini Live API

> How to use the Gemini Live API with LiveKit Agents.

## Overview

Google's [Gemini Live API](https://ai.google.dev/gemini-api/docs/live) enables low-latency, two-way interactions that use text, audio, and video input, with audio output and text transcripts. Gemini Live models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) and the [Google plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials instead of a separate Google API key, and LiveKit Cloud bills you for usage. Use the plugin instead if you want to manage your own billing, use Vertex AI, or use a Gemini Live model that LiveKit Inference doesn't serve.

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access Gemini Live models without a separate Google API key. The following table lists the Gemini Live models available through LiveKit Inference.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Gemini 3.8 Live | `google/gemini-3.8-live` | Turn-based | ✓ |
| Gemini 3.8 Live Extended Thinking | `google/gemini-3.8-live-extended-thinking` | Turn-based |  |
| Gemini 4 Live | `google/gemini-4-live` | Turn-based |  |
| Gemini Live 1 | `google/gemini-live-1` | Turn-based |  |
| Gemini Live Duplex 1 | `google/gemini-live-duplex-1` | Full-duplex |  |

The model ID `google/gemini-live` is an alias for `google/gemini-3.8-live`.

### Usage

Use the `RealtimeModel` class from the `inference` module to run Gemini Live models through LiveKit Inference. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="google/gemini-3.8-live", voice="Puck"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'google/gemini-3.8-live', voice: 'Puck' }),
});

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly. In Node.js, these parameters are `apiKey` and `apiSecret`.

### Parameters

The following are the main parameters for configuring Gemini Live models with LiveKit Inference. For a complete list, see the API reference for [Python](https://docs.livekit.io/reference/python/livekit/agents/inference/realtime/index.html) and [Node.js](https://docs.livekit.io/reference/agents-js/interfaces/agents.inference.RealtimeModelOptions.html).

- **`model`** _(string)_: The model to use. Must be a Gemini Live model ID from the [models list](#inference), including the `google/` prefix.

- **`voice`** _(string)_ (optional) - Default: `'Puck'`: Name of the Gemini Live voice. If you don't set a Gemini voice, LiveKit Inference uses `Puck`. For a full list, see [Voices](https://ai.google.dev/gemini-api/docs/live#change-voices).

- **`reasoning`** _(RealtimeReasoning | None)_ (optional): Reasoning configuration. Applies only to `google/gemini-3.8-live-extended-thinking`, which defaults to `low` effort.

- **`api_key`** _(string)_ (optional): LiveKit API key. Defaults to the `LIVEKIT_API_KEY` environment variable.

In Node.js, use `apiKey`.

- **`api_secret`** _(string)_ (optional): LiveKit API secret. Defaults to the `LIVEKIT_API_SECRET` environment variable.

In Node.js, use `apiSecret`.

### String descriptors

As a shortcut, you can also pass the [model ID](#inference) directly to the `llm` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="google/gemini-3.8-live",
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
  llm: 'google/gemini-3.8-live',
});

```

## Plugin

Use the Google plugin to connect directly to the Gemini Live API or Vertex AI with your own credentials. The plugin includes a `RealtimeModel` class for building voice agents, and a `GeminiLiveDuplexModel` class for [Gemini Live Duplex 1](#gemini-live-duplex-1).

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the Google plugin:

**Python**:

```shell
uv add "livekit-agents[google]~=1.9.4"

```

---

**Node.js**:

```shell
pnpm add "@livekit/agents-plugin-google@1.x"

```

### Authentication

The Google plugin requires authentication based on your chosen service:

- For Vertex AI, set the `GOOGLE_APPLICATION_CREDENTIALS` environment variable to the path of the service account key file, or use another Google Cloud authentication method. For more information about mounting files as secrets when deploying to LiveKit Cloud, see [File-mounted secrets](https://docs.livekit.io/deploy/agents/secrets.md#file-mounted-secrets).
- For the Google Gemini API, set the `GOOGLE_API_KEY` environment variable.

### Usage

Use the Gemini Live API within an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import google

session = AgentSession(
    llm=google.realtime.RealtimeModel(
        voice="Puck",
        temperature=0.8,
        instructions="You are a helpful assistant",
    ),
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-2.5-flash-native-audio-preview-12-2025",
      voice: "Puck",
      temperature: 0.8,
      instructions: "You are a helpful assistant",
   }),
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the plugin reference links in the [Additional resources](#additional-resources) section.

- **`instructions`** _(string)_ (optional): System instructions to better control the model's output and specify tone and sentiment of responses. To learn more, see [System instructions](https://ai.google.dev/gemini-api/docs/live#system-instructions).

- **`model`** _(LiveAPIModels | string)_ - Default: `gemini-2.5-flash-native-audio-preview-12-2025`: Live API model to use. The default depends on the API. The Gemini API defaults to `gemini-2.5-flash-native-audio-preview-12-2025`, and Vertex AI defaults to `gemini-live-2.5-flash-native-audio`.

- **`api_key`** _(string)_ - Environment: `GOOGLE_API_KEY`: Google Gemini API key.

- **`voice`** _(Voice | string)_ - Default: `Puck`: Name of the Gemini Live API voice. For a full list, see [Voices](https://ai.google.dev/gemini-api/docs/live#change-voices).

- **`modalities`** _(list[Modality])_ (optional) - Default: `["AUDIO"]`: List of response modalities to use. Set to `["TEXT"]` to use the model in text-only mode with a [separate TTS plugin](#separate-tts).

- **`vertexai`** _(boolean)_ - Default: `false` - Environment: `GOOGLE_GENAI_USE_VERTEXAI`: If set to true, use Vertex AI. Model availability differs between Vertex AI and the Gemini API. If the plugin doesn't recognize the model for the API you chose, it logs a warning but still connects. If the API doesn't serve that model, the connection fails.

- **`project`** _(string)_ (optional) - Environment: `GOOGLE_CLOUD_PROJECT`: Google Cloud project ID to use for the API (if `vertexai=True`). By default, it uses the project in the service account key file (set using the `GOOGLE_APPLICATION_CREDENTIALS` environment variable).

- **`location`** _(string)_ (optional) - Environment: `GOOGLE_CLOUD_LOCATION`: Google Cloud location to use for the API (if `vertexai=True`). By default, it uses the location from the service account key file or `us-central1`.

- **`thinking_config`** _(ThinkingConfig)_ (optional): Configuration for the model's thinking mode, if supported. For more information, see [Thinking](#thinking).

- **`enable_affective_dialog`** _(boolean)_ (optional) - Default: `false`: Enable affective dialog on supported native audio models. Not supported on Gemini 3.1 models. For more information, see [Affective dialog](https://ai.google.dev/gemini-api/docs/live-guide#affective-dialog).

- **`proactivity`** _(boolean)_ (optional) - Default: `false`: Enable proactive audio, where the model can decide not to respond to certain inputs. Requires a native audio model. Not supported on Gemini 3.1 models. For more information, see [Proactive audio](https://ai.google.dev/gemini-api/docs/live-guide#proactive-audio).

- **`media_resolution`** _(MediaResolution | Literal['MEDIA_RESOLUTION_UNSPECIFIED', 'MEDIA_RESOLUTION_LOW', 'MEDIA_RESOLUTION_MEDIUM', 'MEDIA_RESOLUTION_HIGH'])_ (optional): Token budget per image or video frame. Lower values cut token cost in exchange for less visual detail. Especially relevant on Gemini 3 models, which default to a larger token budget than 2.5. For exact token counts per model, see [Media resolution](https://ai.google.dev/gemini-api/docs/media-resolution).

- **`tool_behavior`** _(Behavior)_ (optional): Whether the model keeps talking while a tool runs (`NON_BLOCKING`) or waits for the result (`BLOCKING`). Applies to every function tool in the session. Defaults to `NON_BLOCKING` on Gemini 3.8 Live, Gemini 4 Live, and Gemini Live 1 models. Required for [reply control](https://docs.livekit.io/reference/agents/events.md#function_tools_executed-reply-required) on the Gemini API.

## Gemini Live 1

Available in:
- [ ] Node.js
- [x] Python

Gemini Live 1 is Google's upgrade to [Gemini 4 Live](#gemini-4-live). It's available through [LiveKit Inference](#inference) and through the [Google plugin](#plugin) on the Gemini API.

### LiveKit Inference

Pass the model ID `google/gemini-live-1` to the `llm` argument of `AgentSession`:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="google/gemini-live-1",
)

```

To set other [parameters](#parameters), use the `RealtimeModel` class from the `inference` module instead, as in `inference.RealtimeModel(model="google/gemini-live-1")`.

Through LiveKit Inference, function tools on Gemini Live 1 use `BLOCKING` behavior. The model waits for each tool result before continuing. LiveKit Inference doesn't pass a thinking level to Gemini Live 1 and ignores the `reasoning` parameter. The model doesn't accept conversation history, so LiveKit Inference drops the agent's earlier replies from the chat context. Changing instructions or tools during a session opens a new connection to Gemini without the earlier conversation.

### Plugin

Pass the model ID `gemini-live-1` to the `RealtimeModel` class in the Google plugin:

```python
session = AgentSession(
    llm=google.realtime.RealtimeModel(model="gemini-live-1"),
)

```

With the plugin, function tools use `NON_BLOCKING` behavior by default. How the model handles a tool call depends on the [thinking level](#thinking). With `minimal` or no `thinking_config`, the model waits silently for the tool result, then speaks. With `low`, `medium`, or `high`, the model briefly says what it's doing while the tool runs. At these levels, setting `tool_behavior` to `BLOCKING` raises a `ValueError`, and the plugin drops `tool_response_scheduling` with a warning. As a result, the model speaks about a tool result even when [reply control](https://docs.livekit.io/reference/agents/events.md#function_tools_executed-reply-required) turns off a reply.

Gemini Live 1 doesn't accept conversation history. The plugin sends the model only new user messages and tool results, and drops earlier chat history and other chat context items with a warning. The `update_instructions()` method doesn't change the current session, and neither do changes to `voice`, `temperature`, or `tool_behavior` through the `update_options()` method. These changes apply only when a new session starts. An [agent handoff](https://docs.livekit.io/agents/logic/agents-handoffs.md) with different instructions, tools, or chat context starts a new session without the earlier conversation. To carry information into the new session, include it in the new agent's instructions.

The `generate_reply()` method sends its `instructions` argument to the model as text input, the same way as user input.

## Gemini Live Duplex 1

Available in:
- [ ] Node.js
- [x] Python

> ℹ️ **Not for always-on agents**
> 
> Google advises against using Gemini Live Duplex 1 in always-on applications. For details, see the [Gemini Live Duplex 1 model page](https://aistudio.google.com/docs/models/gemini-live-duplex-1).

Gemini Live Duplex 1 is a [full-duplex model](https://docs.livekit.io/agents/models/realtime.md#realtime-model-types). The model listens and speaks at the same time, decides when each turn starts and stops, and can give short acknowledgments such as "uh-huh" while the user talks. The model uses Google's Live Interactions API instead of the Live API, so LiveKit Inference and the Google plugin each provide a separate class for it, `GeminiLiveDuplexModel`. Gemini Live Duplex 1 is available through [LiveKit Inference](#inference) and through the [Google plugin](#plugin) on the Gemini API. For more about how agents behave with full-duplex models, see [Full-duplex models](https://docs.livekit.io/agents/models/realtime.md#duplex-models).

### LiveKit Inference

Pass a `GeminiLiveDuplexModel` from the `inference` module to the `llm` argument of `AgentSession`, with the model ID `google/gemini-live-duplex-1`:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.GeminiLiveDuplexModel(model="google/gemini-live-duplex-1", voice="Kore"),
)

```

You can also pass the model ID directly to the `llm` argument, as in `llm="google/gemini-live-duplex-1"`.

The class takes the same `voice`, `language`, and `thinking_level` parameters as the [plugin class](#gemini-live-duplex-1-parameters), and uses your LiveKit Cloud credentials instead of a Google API key. Through LiveKit Inference, the model supports function tools only. Passing a provider tool, such as `google.tools.GoogleSearch()`, raises a `RealtimeError`. The [limitations](#gemini-live-duplex-1-limitations) of the model apply to both LiveKit Inference and the plugin.

### Plugin

Pass a `GeminiLiveDuplexModel` from the Google plugin to the `llm` argument of `AgentSession`. The class uses the model ID `gemini-live-duplex-1`.

```python
from livekit.agents import AgentSession
from livekit.plugins import google

session = AgentSession(
    llm=google.realtime.GeminiLiveDuplexModel(voice="Kore"),
)

```

### Parameters

The following are the main parameters of the plugin's `GeminiLiveDuplexModel` class. The LiveKit Inference class takes the same parameters, except that `api_key` and `api_secret` are your LiveKit API key and secret.

- **`voice`** _(string)_ (optional): Name of a prebuilt Gemini voice, such as `Kore` or `Puck`. If unset, the Gemini API uses `Fola`.

- **`language`** _(string)_ (optional): Language the model speaks. Gemini Live Duplex 1 supports only `en-US`. LiveKit Agents converts other forms of the code, such as `en_us`, to `en-US`.

- **`thinking_level`** _("low" | "medium" | "high")_ (optional): Depth of the background reasoning that runs alongside the conversation. If unset, the Gemini API uses `medium`.

- **`api_key`** _(string)_ - Environment: `GOOGLE_API_KEY`: Google Gemini API key. If unset, the plugin reads `GOOGLE_API_KEY`, then `GEMINI_API_KEY`.

### Tools

With the plugin, Gemini Live Duplex 1 supports function tools and the `google.tools.GoogleSearch()` provider tool. The plugin ignores other provider tools and logs a warning. The model keeps talking while a tool runs, then speaks about the result. The API has no way to send a result silently, so the model can speak about a result even when the tool turns off a reply with [reply control](https://docs.livekit.io/reference/agents/events.md#function_tools_executed-reply-required).

### Limitations

Gemini Live Duplex 1 has the following limitations:

- You set instructions, voice, and tools when the session starts. Calling `update_instructions()` or `update_tools()` with new values raises a `RealtimeError`.
- An [agent handoff](https://docs.livekit.io/agents/logic/agents-handoffs.md) with different instructions, tools, or chat context starts a new session. The new session doesn't include the earlier conversation.
- The model doesn't accept text input or chat history. The agent sends only tool results to the model. It drops other chat context items and logs a warning.
- The `generate_reply()` method fails with a `RealtimeError`. To have the agent greet the user, ask for a greeting in the instructions.
- The agent ignores the `tool_choice` parameter and logs a warning.
- The Live Interactions API doesn't support session resumption. If the connection drops, the agent starts a new session without the earlier conversation.
- With [video input](#video-input) on, the agent sends at most one frame per second.

## Gemini 4 Live

Gemini 4 Live is available through [LiveKit Inference](#inference) and through the [Google plugin](#plugin) on the Gemini API.

### LiveKit Inference

Use the model ID `google/gemini-4-live` with the `RealtimeModel` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="google/gemini-4-live"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'google/gemini-4-live' }),
});

```

Through LiveKit Inference, function tools on Gemini 4 Live use `BLOCKING` behavior. The model waits for each tool result before continuing. Changing instructions or tools during a session opens a new connection to Gemini. LiveKit Inference then replays the conversation into the new connection.

### Plugin

Pass the model ID `gemini-4-live` to the `RealtimeModel` class in the Google plugin:

**Python**:

```python
session = AgentSession(
    llm=google.realtime.RealtimeModel(model="gemini-4-live"),
)

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-4-live",
   }),
});

```

With the plugin, Gemini 4 Live accepts new instructions and tools during a session:

- The `update_instructions()` method replaces the system instructions for the session. On other Gemini API models, the plugin sends new instructions as a model turn instead. [Gemini Live 1](#gemini-live-1) applies them only in a new session.
- The `update_tools()` method changes the tools for the session without reconnecting. On other Gemini API models, the plugin closes the session and reconnects with the new tools.

In Node.js, these methods are `updateInstructions()` and `updateTools()`.

As on Gemini 3.8 Live, function tools default to `NON_BLOCKING` behavior. To change the default, set the [`tool_behavior`](#plugin-parameters) parameter.

## Gemini 3.8

> ℹ️ **Minimum plugin versions**
> 
> Using `gemini-3.8-live` with Vertex AI requires `livekit-plugins-google` 1.8.5 or later (Python) or `@livekit/agents-plugin-google` 1.9.2 or later (Node.js).

The `gemini-3.8-live` model is available on both the Gemini API and Vertex AI. To use it on Vertex AI, set `vertexai` to true and provide your Google Cloud project and location:

**Python**:

```python
session = AgentSession(
    llm=google.realtime.RealtimeModel(
        model="gemini-3.8-live",
        vertexai=True,
        project="my-project",
        location="eu",
    ),
)

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-3.8-live",
      vertexai: true,
      project: "my-project",
      location: "eu",
   }),
});

```

## Gemini 3.1 compatibility

> ℹ️ **Note**
> 
> Mid-session updates on `gemini-3.1-flash-live-preview` require `livekit-plugins-google` 1.8.2 or later (Python) or `@livekit/agents-plugin-google` 1.9.0 or later (Node.js). Earlier versions close the session with a 1007 error or ignore the update.

On current plugin versions, `generate_reply()`, `update_instructions()`, and `update_chat_ctx()` all work with 3.1 models, including agent handoffs that use `session.update_agent()` and multi-agent architectures that switch instructions mid-session. Basic voice conversations, tool calling, and audio I/O behave the same as on 2.5.

#### Other breaking changes

These changes also apply when migrating from Gemini 2.5 to 3.1:

- Affective dialog and proactive audio are not supported. Remove these options from your configuration.
- Asynchronous function calling is not supported. The model pauses and waits for your tool response before continuing.
- The `thinkingConfig` parameter uses `thinkingLevel` (options: `"minimal"`, `"low"`, `"medium"`, `"high"`) instead of `thinkingBudget`. The default is `"minimal"` for lowest latency.

#### Migrating from 2.5 to 3.1

To use the 3.1 model, update the model parameter:

**Python**:

```python
session = AgentSession(
    llm=google.realtime.RealtimeModel(
        model="gemini-3.1-flash-live-preview",
        voice="Puck",
        instructions="You are a helpful assistant",
    ),
)

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-3.1-flash-live-preview",
      voice: "Puck",
      instructions: "You are a helpful assistant",
   }),
});

```

Additional changes when migrating:

- Remove `enable_affective_dialog` and `proactivity` parameters if set.
- Replace `thinkingBudget` with `thinkingLevel` in your `thinking_config`.

For the full list of changes, see [Google's migration guide](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview#migrating).

### Provider tools

See [Gemini LLM provider tools](https://docs.livekit.io/agents/models/llm/gemini.md#provider-tools) for more information about tools that enable the model to use built-in capabilities executed on the model server.

### Turn detection

The Gemini Live API includes built-in VAD-based turn detection, enabled by default. To use LiveKit's [multimodal turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-turn-detector) instead, configure the model to disable automatic activity detection. The multimodal turn detector operates directly on audio, so no separate STT model is required.

**Python**:

```python
from google.genai import types
from livekit.agents import AgentSession, TurnHandlingOptions, inference

session = AgentSession(
   turn_handling=TurnHandlingOptions(
      turn_detection=inference.TurnDetector(),
   ),
   llm=google.realtime.RealtimeModel(
      realtime_input_config=types.RealtimeInputConfig(
         automatic_activity_detection=types.AutomaticActivityDetection(
            disabled=True,
         ),
      ),
   ),
)

```

---

**Node.js**:

```typescript
import { inference } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-2.5-flash-native-audio-preview-12-2025",
      realtimeInputConfig: {
         automaticActivityDetection: {
            disabled: true,
         },
      },
   }),
   turnHandling: {
      turnDetection: new inference.TurnDetector(),
   },
});

```

### Thinking

Thinking lets the model reason internally before it responds. More thinking can improve responses to complex requests but adds latency. Configure it with the `thinking_config` parameter. The setting that controls how much the model thinks depends on the model:

| Model | Setting |
| --- | --- |
| Gemini 2.5 | `thinking_budget` |
| `gemini-3.1-flash-live-preview` | `thinking_level`: `minimal` (default), `low`, `medium`, `high` |
| `gemini-3.8-live-extended-thinking` | `thinking_level`: `low`, `medium`, `high`. Gemini API only. |
| `gemini-3.8-live` | Not configurable. Omit `thinking_config`. |
| `gemini-live-1` | `thinking_level`: `minimal`, `low`, `medium`, `high` |

The plugin doesn't include the model's thoughts in transcripts.

For more information, see [Live API thinking](https://ai.google.dev/gemini-api/docs/live-api/thinking) in the Gemini API docs.

### Video input

Available in:
- [ ] Node.js
- [x] Python

The Gemini Live API supports live video input. When enabled, the agent receives frames from the user's camera or screen share and streams them natively within the Gemini realtime protocol alongside the audio session.

To enable video, set `video_input=True` in your `RoomOptions`:

** Filename: `agent.py`**

```python
class VideoAssistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant with live video input from your user.",
            llm=google.realtime.RealtimeModel(
                voice="Puck",
                temperature=0.8,
            ),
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
from livekit.plugins import google

```

By default, the agent samples one frame per second while the user speaks and about one frame every three seconds otherwise. To control the frame rate, pass a [`video_sampler`](https://docs.livekit.io/agents/logic/sessions.md#video_sampler) to the `AgentSession`.

For more details on video input configuration, see [Live video input](https://docs.livekit.io/agents/multimodality/vision/video.md#live-video-input).

### Usage with separate TTS

> ℹ️ **Note**
> 
> Please refer to [this open Google issue](https://github.com/googleapis/python-genai/issues/1780) and note that this architecture only works with non-native-audio models.

You can combine Gemini Live API and a separate [TTS instance](https://docs.livekit.io/agents/models/tts.md) to build a realtime hybrid architecture. This configuration allows you to gain the benefits of realtime speech comprehension while maintaining complete control over the speech output.

**Python**:

```python
from google.genai.types import Modality

session = AgentSession(
    llm=google.realtime.RealtimeModel(modalities=[Modality.TEXT]),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
)

```

---

**Node.js**:

```typescript

import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
   llm: new google.beta.realtime.RealtimeModel({
      model: "gemini-2.5-flash-native-audio-preview-12-2025",
      modalities: [google.types.Modality.TEXT],
   }),
   tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
});

```

## Additional resources

The following resources provide more information about using Gemini with LiveKit Agents.

- **[Gemini docs](https://ai.google.dev/gemini-api/docs/live)**: Gemini Live API documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Gemini Live API.

- **[Google AI ecosystem guide](https://docs.livekit.io/agents/integrations/google.md)**: Overview of the entire Google AI and LiveKit Agents integration.

- **[Gemini Live vision assistant](https://docs.livekit.io/reference/recipes/gemini_live_vision.md)**: Build a vision-aware voice assistant with Gemini Live.

---

This document was rendered at 2026-12-24T14:31:39.003Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/gemini.md](https://docs.livekit.io/agents/models/realtime/gemini.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).