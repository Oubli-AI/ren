LiveKit docs › Build Agents › Models › LLM › Additional models › VLM Run

---

# VLM Run LLM plugin guide

> How to use the VLM Run LLM plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [VLM Run](https://vlm.run/) as an LLM provider for your voice agents. The VLM Run gateway serves two kinds of models:

- [Chat completions](#chat-completions) models, such as Qwen, Gemma, and Gemini, through an OpenAI-compatible API. Python uses them through the OpenAI plugin (`openai.LLM.with_vlmrun()`), and Node.js uses the `@livekit/agents-plugin-vlmrun` package.
- [Vision](#vision) models that answer the user's question about a camera frame, through the WebSocket API on the gateway. Python uses them through the VLM Run plugin (`vlmrun.LLM`).

VLM Run also provides a [decision model](https://docs.livekit.io/agents/models/decision/vlmrun.md).

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[openai,vlmrun]~=1.9.7"

```

The `openai` extra provides chat completions, and the `vlmrun` extra provides the vision model.

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-vlmrun@1.x

```

### Authentication

VLM Run requires a [VLM Run API key](https://app.vlm.run/).

Set `VLMRUN_API_KEY` in your `.env` file:

```shell
VLMRUN_API_KEY=<your-vlmrun-api-key>

```

## Chat completions

Use a VLM Run chat completions model within an `AgentSession` or as a standalone LLM service. For example, you can use this LLM in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM.with_vlmrun(
        model="qwen/qwen3.8-27b",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as vlmrun from '@livekit/agents-plugin-vlmrun';

const session = new voice.AgentSession({
  llm: new vlmrun.LLM({
    model: 'qwen/qwen3.8-27b',
  }),
  // ... tts, stt, vad, turnHandling, etc.
});

```

Chat completions models read images in the chat context. To send camera frames to the model, see [Sample video frames](https://docs.livekit.io/agents/multimodality/vision/video.md#video-frames).

Tool calling support depends on the model. To learn which models support it, see [OpenAI compatibility](https://docs.vlm.run/gateway/openai-compatibility) in the VLM Run documentation.

### Timeouts

Requests to the VLM Run gateway can take longer than the 10-second default LLM timeout in LiveKit Agents. The gateway allows `qwen/qwen3.8-27b` up to 60 seconds to return its first token. The plugin sets a default request timeout of 70 seconds to cover that limit.

The gateway allows hosted models such as Gemini up to 120 seconds. The Node.js plugin sets a 130-second timeout for these models. In Python, set a timeout longer than 120 seconds when you use these models.

To set a different timeout, pass LLM connection options to the `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession, APIConnectOptions, SessionConnectOptions
from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM.with_vlmrun(),
    conn_options=SessionConnectOptions(
        llm_conn_options=APIConnectOptions(timeout=130.0),
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

Passing an `APIConnectOptions` object replaces the 70-second default, so set `timeout` whenever you pass one.

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as vlmrun from '@livekit/agents-plugin-vlmrun';

const session = new voice.AgentSession({
  llm: new vlmrun.LLM(),
  connOptions: {
    llmConnOptions: { timeoutMs: 130_000 },
  },
  // ... tts, stt, vad, turnHandling, etc.
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the plugin reference links in the [Additional resources](#additional-resources) section.

- **`model`** _(str | VLMRunChatModels)_ (optional) - Default: `qwen/qwen4-35b-a3b`: Gateway model ID. Supported models include open-weight models such as `qwen/qwen4-35b-a3b`, `qwen/qwen3.8-27b`, and `google/gemma4-26b-a4b-it`, and hosted models such as Gemini, Kimi, MiniMax, and Muse. The Node.js default is `qwen/qwen3.8-27b`. To learn more, see the [VLM Run gateway documentation](https://docs.vlm.run/gateway/introduction).

- **`temperature`** _(float)_ (optional): Sampling temperature that controls the randomness of the model's output. Higher values make the output more random, while lower values make it more focused and deterministic. Range of valid values can vary by model.

Creating the LLM raises an error if the model doesn't accept the `temperature` parameter.

- **`top_p`** _(float)_ (optional): Probability cutoff for sampling. The model picks only from the most likely tokens that together reach this probability, so lower values make replies more focused. Valid values are between `0` and `1`.

- **`tool_choice`** _(ToolChoice | Literal['auto', 'required', 'none'])_ (optional): Controls how the model uses tools. String options are as follows:

- `'auto'`: Let the model decide.
- `'required'`: Force tool usage.
- `'none'`: Disable tool usage.

- **`extra_body`** _(dict[str, Any])_ (optional): Gateway-specific request fields, such as `method` or `method_params`, sent with each request.

- **`base_url`** _(str)_ (optional) - Default: `https://gateway.vlm.run/openai`: URL of the chat completions API on the gateway. Python doesn't read the gateway environment variables here. In Node.js, `baseURL` is the gateway root URL and defaults to `VLMRUN_GATEWAY_BASE_URL`, then `VLMRUN_GATEWAY_URL`, then `https://gateway.vlm.run`.

## Vision

Available in:
- [ ] Node.js
- [x] Python

In an STT-LLM-TTS pipeline, the `vlmrun.LLM` class in the VLM Run plugin answers the user's question about a camera frame. The class connects to the gateway's WebSocket API directly, not through the OpenAI-compatible client. For each reply, the model receives the agent's instructions, the text of the latest user message, and the latest image in the conversation. Unlike chat completions models, the vision model ignores the agent's tools, with a warning, and doesn't read conversation history.

Use an agent that adds the latest camera frame in the `on_user_turn_completed` node, such as the one in [Sample video frames](https://docs.livekit.io/agents/multimodality/vision/video.md#video-frames). Then create the session with `vlmrun.LLM` and turn off [preemptive generation](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation):

```python
from livekit.agents import AgentSession
from livekit.plugins import vlmrun

session = AgentSession(
    llm=vlmrun.LLM(),
    turn_handling={"preemptive_generation": {"enabled": False}},
    # ... stt, tts, vad, etc.
)

```

Preemptive generation calls the LLM before the `on_user_turn_completed` node adds the frame. Adding the frame doesn't invalidate that early reply, so the agent speaks it. The reply is about an earlier frame, or there's no reply when the conversation has no earlier frame.

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/vlmrun/index.html#livekit.plugins.vlmrun.LLM).

- **`model`** _(str | VisionModels)_ (optional) - Default: `google/gemma4-e2b-it:realtime`: Gateway model ID with realtime support. Detection and OCR models get the question only when a session opens. To learn more, see [Realtime models](https://docs.vlm.run/gateway/realtime-models) in the VLM Run documentation.

- **`max_tokens`** _(int)_ (optional): Maximum number of tokens in each reply.

- **`image_encode_options`** _(images.EncodeOptions)_ (optional): Encoding options for each frame the plugin sends. By default, the plugin encodes frames as JPEG images that fit within 1024 by 1024 pixels.

- **`base_url`** _(str)_ (optional): Gateway root URL. Defaults to the `VLMRUN_GATEWAY_BASE_URL` environment variable, then `VLMRUN_GATEWAY_URL`, then `https://gateway.vlm.run`.

### Considerations

The VLM Run vision model has some differences from other LLMs:

- The model gives no reply until the conversation has an image, as a `VideoFrame` object or a `data:` URL. The plugin can't fetch image URLs. To greet the user, use `session.say()`.
- The model doesn't stream. Each reply arrives whole.
- VLM Run limits how many sessions each plan can open at once and per day. To learn more, see [WebSocket sessions](https://docs.vlm.run/gateway/rate-limits#websocket-sessions) in the VLM Run documentation.

## Additional resources

The following resources provide more information about using VLM Run with LiveKit Agents.

- **[VLM Run docs](https://docs.vlm.run/gateway/introduction)**: VLM Run's gateway documentation.

- **[VLM Run decision model](https://docs.livekit.io/agents/models/decision/vlmrun.md)**: Use VLM Run models as a decision model for your agents.

- **[Realtime vision demo](https://realtime-vision.livekit.space/)**: A live demo of an agent that uses VLM Run models to analyze camera video in realtime.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and VLM Run.

---

This document was rendered at 2026-12-24T14:31:38.716Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/llm/vlmrun.md](https://docs.livekit.io/agents/models/llm/vlmrun.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).