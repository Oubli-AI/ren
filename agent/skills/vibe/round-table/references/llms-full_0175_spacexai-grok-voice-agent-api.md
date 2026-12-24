
## SpaceXAI Grok Voice Agent API

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?llm=xai%2Fgrok-4.3&tts=xai%2Fgrok-4.3&ttsVoice=Ara&modelMode=realtime)**: Create a new agent in your browser using xai/grok-4.3

## Overview

The [Grok Voice Agent API](https://docs.x.ai/docs/guides/voice) enables low-latency, two-way voice interactions using Grok models. The Grok Voice Agent API is compatible with OpenAI's Realtime API. It's available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) and the [SpaceXAI plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials instead of a separate SpaceXAI API key, and LiveKit Cloud bills you for usage. Use the plugin instead if you want to manage your own billing.

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access Grok Voice Agent models without a separate SpaceXAI API key. The following table lists the SpaceXAI realtime models available through LiveKit Inference.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Grok Voice 3.0 | `xai/grok-voice-3.0` | Turn-based |  |

### Usage

Use the `RealtimeModel` class from the `inference` module to run Grok Voice Agent models through LiveKit Inference. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="xai/grok-voice-3.0", voice="eve"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'xai/grok-voice-3.0', voice: 'eve' }),
});

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly. In Node.js, these parameters are `apiKey` and `apiSecret`.

### Parameters

The following are the main parameters for configuring Grok Voice Agent models with LiveKit Inference. For a complete list, see the API reference for [Python](https://docs.livekit.io/reference/python/livekit/agents/inference/realtime/index.html) and [Node.js](https://docs.livekit.io/reference/agents-js/interfaces/agents.inference.RealtimeModelOptions.html).

- **`model`** _(string)_: The model to use. Must be a SpaceXAI model ID from the [models list](#inference), including the `xai/` prefix.

- **`voice`** _(string)_ (optional) - Default: `'eve'`: Voice to use for speech generation. The default is `eve`. For a list of available voices, see [Available voices](https://docs.x.ai/docs/guides/voice/agent#available-voices).

- **`turn_detection`** _(TurnDetection | None)_ (optional): Configuration for turn detection. LiveKit Inference enables server VAD by default with the following settings: `threshold=0.5`, `prefix_padding_ms=300`, `silence_duration_ms=200`. For more information, see [Turn detection](#turn-detection).

In Node.js, use `turnDetection`.

- **`input_audio_transcription`** _(AudioTranscription | None)_ (optional): Configuration for transcribing user audio. LiveKit Inference uses the `grok-transcribe` model by default.

In Node.js, use `inputAudioTranscription`.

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
    llm="xai/grok-voice-3.0",
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
  llm: 'xai/grok-voice-3.0',
});

```

## Plugin

Use the SpaceXAI plugin to connect directly to the Grok Voice Agent API with your own API key. The plugin includes a `RealtimeModel` class for building voice agents.

### Installation

Install the SpaceXAI plugin:

**Python**:

```shell
uv add "livekit-agents[xai]~=1.8"

```

---

**Node.js**:

```shell
pnpm add "@livekit/agents-plugin-xai@1.x"

```

### Authentication

The SpaceXAI plugin requires a [SpaceXAI API key](https://console.x.ai/).

Set `XAI_API_KEY` in your `.env` file.

### Usage

Use the Grok Voice Agent API within an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import xai

session = AgentSession(
    llm=xai.realtime.RealtimeModel(voice="Ara"),
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as xai from '@livekit/agents-plugin-xai';

const session = new voice.AgentSession({
   llm: new xai.realtime.RealtimeModel({ voice: "Ara" }),
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the plugin reference links in the [Additional resources](#additional-resources) section.

- **`model`** _(str)_ (optional) - Default: `'grok-voice-latest'`: Model ID for the Grok Voice Agent API. The default is `grok-voice-latest` in Python and `grok-voice-think-fast-1.0` in Node.js. For the full list, see [the SpaceXAI documentation](https://docs.x.ai/developers/model-capabilities/audio/voice-agent#model-selection).

- **`voice`** _(str)_ (optional) - Default: `'ara'`: Voice to use for speech generation. For a list of available voices, see [Available voices](https://docs.x.ai/docs/guides/voice/agent#available-voices).

- **`api_key`** _(str)_ - Environment: `XAI_API_KEY`: SpaceXAI API key.

- **`turn_detection`** _(TurnDetection | None)_ (optional): Configuration for turn detection. Server VAD is enabled by default with the following settings: `threshold=0.5`, `prefix_padding_ms=300`, `silence_duration_ms=200`.

- **`input_audio_transcription`** _(AudioTranscription | None)_ (optional) - Default: `AudioTranscription(model="grok-transcribe")`: Configuration for transcribing user audio. The plugin emits interim transcripts while the user speaks.

In Node.js, use `inputAudioTranscription`.

- **`speed`** _(float)_ (optional) - Default: `1.0`: Speaking speed of the model's responses. `1.0` is normal speed. Lower values slow speech down and higher values speed it up, from `0.7` to `1.5`.

### Tools

> ℹ️ **Note**
> 
> `ProviderTools` are only available in Python.

SpaceXAI supports **provider tools** that enable the model to use built-in capabilities executed on the model server. These tools can be used alongside function tools defined in your agent's codebase.

Available tools include:

- `XSearch`: Perform keyword search, semantic search, user search, and thread fetch on X
- `WebSearch`: Search the web and browse pages
- `FileSearch`: Search uploaded knowledge bases ([collections](https://docs.x.ai/docs/key-information/collections)) on SpaceXAI

For example, the following code shows an agent that retrieves top trending topics and passes them to a function tool for summarization.

```python
from livekit.agents import Agent, AgentSession, RunContext
from livekit.plugins import xai

class MyAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="you are an AI assistant that have the capability of searching X",
            llm=xai.realtime.RealtimeModel(),
            tools=[xai.realtime.XSearch()],
        )

    @function_tool
    async def summarize_trending_topics(self, context: RunContext, topics: list[str]) -> str:
        """Summarizes the trending topics, which are provided by other tools.
        
        Args:
            topics: The trending topics on X
        """

        if len(topics) > 3:
            topics = topics[:3]
        
        return f"The top three topics are: {topics}"

```

## Initiating speech

Available in:
- [ ] Node.js
- [x] Python

The SpaceXAI plugin supports [`session.say()`](https://docs.livekit.io/agents/multimodality/audio.md#session-say) to speak a predefined message without a separate TTS plugin. If your session also includes a TTS plugin, `say()` uses that TTS plugin instead. The message is always added to the chat context, even if you pass `add_to_chat_ctx=False`.

## Turn detection

The Grok Voice Agent API includes built-in VAD-based turn detection, enabled by default with optimized settings:

**LiveKit Inference**:

** Filename: `agent.py`**

```python
from livekit.agents import AgentSession, inference
from openai.types.realtime.realtime_audio_input_turn_detection import ServerVad

session = AgentSession(
    llm=inference.RealtimeModel(
        model="xai/grok-voice-3.0",
        turn_detection=ServerVad(
            type="server_vad",
            threshold=0.5,
            prefix_padding_ms=300,
            silence_duration_ms=200,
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
    model: 'xai/grok-voice-3.0',
    turnDetection: {
      type: 'server_vad',
      threshold: 0.5,
      prefix_padding_ms: 300,
      silence_duration_ms: 200,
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
from livekit.agents import AgentSession
from livekit.plugins import xai
from openai.types.beta.realtime.session import TurnDetection

session = AgentSession(
    llm=xai.realtime.RealtimeModel(
        turn_detection=TurnDetection(
            type="server_vad",
            threshold=0.5,
            prefix_padding_ms=300,
            silence_duration_ms=200,
            create_response=True,
            interrupt_response=True,
        )
    ),
)

```

** Filename: `agent.ts`**

```typescript
import { voice } from '@livekit/agents';
import * as xai from '@livekit/agents-plugin-xai';

const session = new voice.AgentSession({
   llm: new xai.realtime.RealtimeModel({ 
        turnDetection: {
            type: 'server_vad',
            threshold: 0.5,
            prefix_padding_ms: 300,
            silence_duration_ms: 200,
            create_response: true,
            interrupt_response: true,
        },
    }),
});

```

- `threshold` — higher values require louder audio to activate, better for noisy environments.
- `prefix_padding_ms` — amount of audio to include before detected speech.
- `silence_duration_ms` — duration of silence to detect speech stop (shorter = faster turn detection).

## Additional resources

The following resources provide more information about using SpaceXAI with LiveKit Agents.

- **[Grok Voice Agent API docs](https://docs.x.ai/docs/guides/voice)**: Grok Voice Agent API documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and SpaceXAI.

- **[SpaceXAI LLM plugin](https://docs.livekit.io/agents/models/llm/spacexai.md)**: Use SpaceXAI Grok as an LLM provider for your agents.

---

##### Additional models

---

## Amazon Nova Sonic integration guide

Available in:
- [ ] Node.js
- [x] Python

## Overview

Amazon [Nova Sonic](https://aws.amazon.com/ai/generative-ai/nova/speech/) is a state-of-the-art speech-to-speech model with a bidirectional audio streaming API. Nova Sonic processes and responds to realtime speech as it occurs, enabling natural, human-like conversational experiences. LiveKit's AWS plugin includes support for Nova Sonic 1.0, Nova Sonic 2.0, and Nova Sonic 2.5 on AWS Bedrock.

### Installation

Install the AWS plugin from PyPI with the `realtime` extra:

```shell
uv add "livekit-plugins-aws[realtime]"

```

### Authentication

The AWS plugin requires AWS credentials. Set the following environment variables in your `.env` file:

```shell
AWS_ACCESS_KEY_ID=<your-aws-access-key-id>
AWS_SECRET_ACCESS_KEY=<your-aws-secret-access-key>

```

### Usage

Use the Nova Sonic API within an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.plugins import aws

# Nova Sonic 2.0 (default) - supports text input and 16 voices
session = AgentSession(
    llm=aws.realtime.RealtimeModel(),
)

# Nova Sonic 2.5 - supports text input and the same voices as Nova Sonic 2.0
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_2_5(
        voice="tiffany",
        turn_detection="MEDIUM"
    ),
)

# Or explicitly specify Nova Sonic 2.0
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_2(
        voice="tiffany",
        turn_detection="MEDIUM"
    ),
)

# Nova Sonic 1.0 - audio-only, 11 voices
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_1(
        voice="matthew"
    ),
)

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/aws/experimental/realtime/realtime_model.html#livekit.plugins.aws.experimental.realtime.realtime_model.RealtimeModel).

- **`model`** _(string)_ (optional) - Default: `"amazon.nova-2-sonic-v1:0"`: Bedrock model ID for realtime inference. Use `"amazon.nova-2-5-sonic"` for Nova Sonic 2.5 or `"amazon.nova-sonic-v1:0"` for Nova Sonic 1.0.

- **`modalities`** _(string)_ (optional) - Default: `"mixed"`: Input/output mode. Valid values are:

- `"mixed"` enables audio and text input (Nova Sonic 2.0 and 2.5).
- `"audio"` enables audio-only (Nova Sonic 1.0).

- **`voice`** _(string)_ (optional) - Default: `"tiffany"`: Name of the Nova Sonic API voice. Nova Sonic 2.0 and 2.5 support 16 voices across 8 languages. Nova Sonic 1.0 supports 11 voices. For a full list, see [Voices](https://docs.aws.amazon.com/nova/latest/userguide/available-voices.html).

- **`turn_detection`** _(string)_ (optional) - Default: `"MEDIUM"`: Turn-taking sensitivity. Valid values are `"HIGH"`, `"MEDIUM"`, and `"LOW"`. To learn more, see [Turn detection sensitivity](#turn-detection).

- **`region`** _(string)_ (optional) - Default: `"us-east-1"`: AWS region of the Bedrock runtime endpoint. Defaults to `"us-east-1"`.

- **`generate_reply_timeout`** _(float)_ (optional) - Default: `10.0`: Timeout in seconds for `generate_reply()` calls. This is the maximum time to wait before aborting the request.

## Turn detection sensitivity

Nova Sonic includes built-in VAD-based turn detection with configurable sensitivity:

- "HIGH": Fast responses, detects pauses quickly. Might interrupt slower speakers.
- "MEDIUM": Balanced turn-taking. Recommended for most use cases.
- "LOW": Patient, waits longer before responding. Best for thoughtful or hesitant speakers.

Configure turn detection when creating the model:

```python
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_2(
        turn_detection="MEDIUM"
    ),
)

```

## Text input with Nova Sonic 2.0 and 2.5

Nova Sonic 2.0 and 2.5 support text input via the `generate_reply()` method, enabling programmatic agent responses. This is useful for having the agent speak first, providing instructions, or simulating user input. Use `modalities="mixed"` to enable text input.

### Parameters

- **`instructions`** _(string)_ (optional): Instructions for the agent to use for the reply. This is sent as a system prompt to guide the model's response.

- **`user_input`** _(string)_ (optional): User input to respond to. This is sent as a user message to the model and added to Nova's conversation context.

### Examples

Make the agent greet users when they join:

```python
class Assistant(Agent):
    async def on_enter(self):
        await self.session.generate_reply(
            instructions="Greet the user warmly and introduce your capabilities"
        )

```

Send instructions to the agent to generate a response:

```python
await session.generate_reply(
    instructions="Greet the user and ask how you can help"
)

```

Send user input to the agent to generate a response:

```python
await session.generate_reply(
    user_input="Hello, I need help with my account"
)

```

### Timeout configuration

Configure a timeout for `generate_reply()` calls:

```python
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_2(
        generate_reply_timeout=15.0  # seconds
    ),
)

```

## Function calling

To use [function tools](https://docs.livekit.io/agents/build/tools.md) with Nova Sonic, define tools with the `@function_tool` decorator and register them on your `Agent`. Nova Sonic invokes them during the conversation and incorporates the results into its spoken response.

Tool results are sent back to Nova Sonic in JSON format, so return a string or any JSON-serializable value such as a `dict`:

```python
from livekit.agents import ToolError, function_tool

@function_tool
async def get_weather(city: str, units: str = "fahrenheit") -> dict[str, str | int] | ToolError:
    """Retrieve the current weather for a city.

    Args:
        city: The city to get the weather for.
        units: Temperature units, either 'celsius' or 'fahrenheit'.
    """
    try:
        weather = await fetch_weather(city, units)
    except Exception as e:
        # After receiving this error, Nova Sonic will inform the user that the request wasn't successful and to try again
        return ToolError(f"Could not get weather for {city}: {e}")

    return {"city": city, "temperature": weather.temperature, "units": units}

```

When a tool returns (or raises) a `ToolError`, the message is delivered to Nova Sonic as `{"error": "<message>"}`, allowing the model to recover gracefully.

## Additional resources

The following resources provide more information about using Nova Sonic with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-aws/)**: The `livekit-plugins-aws` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/aws/experimental/realtime/index.html)**: Reference for the Nova Sonic integration.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-aws/livekit/plugins/aws/)**: View the source or contribute to the LiveKit AWS plugin.

- **[Nova Sonic docs](https://docs.aws.amazon.com/nova/latest/userguide/speech.html)**: Nova Sonic API documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Amazon Nova Sonic.

- **[AWS AI ecosystem guide](https://docs.livekit.io/agents/integrations/aws.md)**: Overview of the entire AWS AI and LiveKit Agents integration.
