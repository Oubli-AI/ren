
## Zoom Voice Agent plugin guide

Available in:
- [ ] Node.js
- [x] Python

## Overview

The [Zoom Voice Agent API](https://developers.zoom.us/docs/ai-services/voice-agent/) runs speech recognition, the language model, and speech synthesis over a single websocket connection. Use the Zoom AI plugin to run a Zoom Voice Agent as the realtime model in an `AgentSession`. Zoom detects turns and handles interruptions, so the agent needs no VAD, STT, or TTS.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[zoom-ai]~=1.9"

```

### Authentication

The Zoom Voice Agent plugin requires a Zoom AI Services API key with the Voice Agent permissions. Sign in to [Zoom AI Services](https://www.zoom.ai/), choose your project, and create the key under **Configure** → **API Keys**. To learn more, see Zoom's [credentials guide](https://developers.zoom.us/docs/ai-services/auth/).

Set `ZOOM_AI_API_KEY` in your `.env` file:

```shell
ZOOM_AI_API_KEY=<your-zoom-ai-api-key>

```

### Usage

Use Zoom Voice Agent in an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    llm=zoom_ai.realtime.RealtimeModel(voice="jenna"),
)

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/realtime/index.html#livekit.plugins.zoom_ai.realtime.RealtimeModel).

- **`voice`** _(string)_ (optional) - Default: `jenna`: English voice for the agent's speech. For the voices and their tones, see Zoom's [voice list](https://developers.zoom.us/docs/ai-services/voice-agent/languages/#voices).

Valid values include `"alex"`, `"ariel"`, `"ava"`, `"brooke"`, `"hazel"`, `"jenna"`, `"mark"`, `"reid"`, `"scott"`, and `"tony"`.

- **`model`** _(string)_ (optional) - Default: `gemma-4`: Model that generates the agent's replies. With the default `llm_provider`, use `"gemma-4"`. With your own provider, set a model ID from that provider. To learn more, see [Use your own model provider](#own-provider).

- **`llm_provider`** _("zoom" | "openai" | "anthropic")_ (optional) - Default: `zoom`: Provider of the model that generates replies. Set to `"zoom"` for Zoom's built-in model, or to `"openai"` or `"anthropic"` for your own provider account.

- **`vocabulary`** _(list[str])_ (optional): Names and terms, such as product names, that Zoom uses to improve transcription accuracy.

- **`reasoning_effort`** _(string)_ (optional): Reasoning level of the model, such as `"low"`. The plugin sends it when the session connects, so you can't change it on a running session.

- **`response_token_limit`** _(int | "inf")_ (optional): Maximum number of tokens in each response. If unset, Zoom uses `"inf"`.

- **`tool_choice`** _("auto" | "none" | "required")_ (optional): Controls how the model uses tools. If unset, Zoom uses `"auto"`. Zoom can't require a particular function, so if you name one, the plugin sends `"required"` instead. The model then calls a tool, but not necessarily the one you named.

Use `update_options()` to change `voice` at any time. You can change `tool_choice` and `vocabulary` only before the conversation starts. After that, Zoom rejects the change with an error. Changes to the agent's instructions and tools apply to the running session.

## Use your own model provider

To run the conversation on your own OpenAI or Anthropic account, set `llm_provider`, set `model` to one of that provider's model IDs, and pass your provider API key in `provider_headers`. Zoom still handles speech recognition and synthesis. In `provider_headers`, use your provider key, not your Zoom AI Services key. Set `provider_metadata` to the context window and maximum output tokens of the model you choose.

```python
from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    llm=zoom_ai.realtime.RealtimeModel(
        llm_provider="openai",
        model="<provider-model-id>",
        provider_headers={"X-Api-Key": "<your-openai-key>"},
        provider_metadata={"context_window": 1000000, "max_output_tokens": 128000},
    ),
)

```

The plugin raises a `ValueError` if `provider_headers` is missing, or if `model` keeps its default, `"gemma-4"`.

## Server events

Use server events to read Zoom data that the standard session events don't include, for example to log Zoom's raw events or to read the Zoom session ID. The Zoom realtime session emits every Zoom server event as a `zoom_server_event_received` event, in addition to the standard session events. Each handler receives the full event, unwrapped from Zoom's `{"type", "payload"}` wrapper. The `session_id` attribute of the session holds the Zoom session ID, and is `None` until Zoom configures the session.

To subscribe to server events, use the agent's `realtime_llm_session` property:

```python
import logging
from typing import Any

from livekit.agents import Agent
from livekit.plugins import zoom_ai

logger = logging.getLogger("agent")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice AI assistant.")

    async def on_enter(self) -> None:
        rt_session = self.realtime_llm_session
        if not isinstance(rt_session, zoom_ai.realtime.RealtimeSession):
            return

        def on_server_event(event: dict[str, Any]) -> None:
            logger.debug("Zoom event %s: %s", rt_session.session_id, event.get("type"))

        rt_session.on("zoom_server_event_received", on_server_event)

```

## Considerations

Zoom Voice Agent has some differences from other realtime model plugins:

- The plugin doesn't expose Zoom's transcription language setting, so conversations use Zoom's default language, English.
- Turn detection, interruptions, and noise reduction use Zoom's built-in settings. You can't configure them or replace them with LiveKit turn detection.
- Replies always use the session instructions. Zoom doesn't take per-reply instructions, so a call to `generate_reply()` with the `instructions` parameter generates a normal reply, and the plugin logs a warning. To greet the user, describe the greeting in the agent's instructions and call `generate_reply()` without `instructions`.
- The model doesn't support [`session.say()`](https://docs.livekit.io/agents/multimodality/audio.md#session-say) on its own. To use `say()`, add a [TTS](https://docs.livekit.io/agents/models/tts.md) to the `AgentSession`.
- You can add only function results to a running conversation. User messages added after the conversation starts, such as typed text input or `generate_reply(user_input=...)`, don't reach the model, and the plugin logs a warning. When the agent starts with an existing chat history, such as after a handoff, the plugin adds the history to the instructions.
- A Zoom session lasts up to 60 minutes. When Zoom ends the session, the plugin reconnects and adds the conversation history to the instructions.

## Additional resources

The following resources provide more information about using Zoom Voice Agent with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-zoom-ai/)**: The `livekit-plugins-zoom-ai` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/realtime/index.html#livekit.plugins.zoom_ai.realtime.RealtimeModel)**: Reference for the Zoom Voice Agent realtime model.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-zoom-ai)**: View the source or contribute to the LiveKit Zoom AI plugin.

- **[Zoom Voice Agent docs](https://developers.zoom.us/docs/ai-services/voice-agent/)**: Zoom's Voice Agent API docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Zoom Voice Agent.

- **[Zoom Scribe STT](https://docs.livekit.io/agents/models/stt/zoom.md)**: Use Zoom Scribe for speech-to-text in an `AgentSession`.

- **[Zoom TTS](https://docs.livekit.io/agents/models/tts/zoom.md)**: Use Zoom TTS for text-to-speech in an `AgentSession`.

---

#### Decision models

---

## Decision models overview

## Overview

A decision model answers questions about a conversation. It doesn't write a reply. Instead, it gives each question a short answer: how likely something is, which option fits best, or a rating on a scale. For example, it can tell your agent whether the caller asked to speak with a person, what the caller wants, or how frustrated the caller is.

A decision model works beside your agent's LLM, which still writes every reply. Your agent uses the answers to decide what to do next, for example to transfer the call, record the reason for the call, or change how the agent replies. To learn how to ask questions and act on the answers, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

You can choose a model served through LiveKit Inference, included with LiveKit Cloud. No separate provider API key is required, and LiveKit Cloud bills you for usage. Use a plugin instead if you prefer to manage billing yourself, or need access to a provider not currently available through LiveKit Inference.

### LiveKit Inference

The following models are available in [LiveKit Inference](https://docs.livekit.io/agents/models.md#inference):

| Model name | Model ID | Provider |
| ---------- | -------- | -------- |
| Gemini Decision 2 | `google/gemini-decision-2` | [Google](https://docs.livekit.io/agents/models/decision/google.md) |
| Microsoft Decision 1.1 | `microsoft/decision-1` | [Microsoft AI](https://docs.livekit.io/agents/models/decision/microsoft-ai.md) |
| GPT-6 Luna (Decisions) | `openai/gpt-6-luna-decisions` | [OpenAI](https://docs.livekit.io/agents/models/decision/openai.md) |

If you don't choose a model, LiveKit Inference uses GPT-6 Luna (Decisions).

### Plugins

The LiveKit Agents framework also includes open source [plugins](https://docs.livekit.io/agents/models.md#plugins) for decision model providers. These plugins require authentication with the provider yourself, usually with an API key. You're responsible for setting up your own account and managing your own billing and credentials. The plugins are listed below, along with their packages for Python and Node.js.

| Provider | Python | Node.js |
| -------- | ------ | ------- |
| [Google](https://docs.livekit.io/agents/models/decision/google.md) | ✓ | ✓ |
| [Hume](https://docs.livekit.io/agents/models/decision/hume.md) | ✓ | ✓ |
| [Microsoft AI](https://docs.livekit.io/agents/models/decision/microsoft-ai.md) | ✓ | ✓ |
| [OpenAI](https://docs.livekit.io/agents/models/decision/openai.md) | ✓ | ✓ |
| [Perplexity](https://docs.livekit.io/agents/models/decision/perplexity.md) | ✓ | ✓ |
| [TypeSafe](https://docs.livekit.io/agents/models/decision/typesafe.md) | ✓ | ✓ |
| [VLM Run](https://docs.livekit.io/agents/models/decision/vlmrun.md) | ✓ | ✓ |
| [Zoom AI](https://docs.livekit.io/agents/models/decision/zoom-ai.md) | ✓ | ✓ |

Have another provider in mind? LiveKit is open source and welcomes [new plugin contributions](https://docs.livekit.io/agents/models/contributing.md).

## Usage

To use a decision model, create it with a model ID from the [models list](#inference). Then give it the conversation and your questions. Each question has a name that you choose, and the answer comes back under that name:

**Python**:

```python
from livekit.agents import inference, llm

decision_model = inference.DecisionModel("openai/gpt-6-luna-decisions")

response = await decision_model.evaluate(
    input="user: Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
    },
)

```

---

**Node.js**:

```typescript
import { inference, llm } from '@livekit/agents';

const decisionModel = new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' });

const response = await decisionModel.evaluate({
  input: 'user: Let me talk to a person.',
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
  },
});

```

You can ask questions whenever your code needs an answer, or let a guardrail ask them automatically in every turn and change the agent's reply based on the answers. To learn more, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

## Additional resources

The following resources cover related topics that may be useful for your application.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.
