LiveKit docs › Build Agents › Models › Realtime › Meta Muse Realtime Voice

---

# Meta Muse Realtime Voice

> How to use the Meta Muse Realtime Voice speech-to-speech model with LiveKit Agents.

## Overview

Muse Realtime Voice is a speech-to-speech model from Meta. It's available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) and the [Meta plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials instead of a separate Meta API key, and LiveKit Cloud bills you for usage. Use the plugin with your own Meta API key if you want to manage your own billing.

Unlike other realtime models, the voice model doesn't call your agent's tools. When a request needs a tool, the voice model delegates it. By default, a backend model on Meta's server calls your tools, and the voice model speaks the answer. You can instead send each request to your own service. To learn more, see [Tools and delegation](#delegation).

## LiveKit Inference

Available in:
- [ ] Node.js
- [x] Python

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access Muse Realtime Voice without a separate Meta API key. LiveKit Inference bills the voice model by connected time, and bills [`responses` delegation](#delegation) by the tokens the backend model uses.

The following table lists the Meta realtime models available through LiveKit Inference.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Muse Realtime Voice 1.0 | `meta/muse-realtime-voice-1.0` | Turn-based |  |

### Usage

Use the `RealtimeModel` class from the `inference` module to run Muse Realtime Voice through LiveKit Inference. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="meta/muse-realtime-voice-1.0", voice="rain"),
)

```

To use the default settings, pass the model ID as a string instead:

```python
session = AgentSession(llm="meta/muse-realtime-voice-1.0")

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly.

### Parameters

The `RealtimeModel` class takes the model ID and your LiveKit credentials in the following parameters. Its `api_key` parameter takes your LiveKit API key, not a Meta API key.

To configure the model, pass any [plugin parameter](#plugin-parameters) to `RealtimeModel` as a keyword argument, such as `voice` in the preceding example.

- **`model`** _(string)_: The model to use. Set to `meta/muse-realtime-voice-1.0`.

- **`api_key`** _(string)_ (optional) - Environment: `LIVEKIT_API_KEY`: LiveKit API key.

- **`api_secret`** _(string)_ (optional) - Environment: `LIVEKIT_API_SECRET`: LiveKit API secret.

## Plugin

Use the Meta plugin to connect directly to Muse Realtime Voice with your own Meta API key.

Available in:
- [ ] Node.js
- [x] Python

### Installation

Install the plugin:

```shell
uv add "livekit-agents[meta]~=1.9.5"

```

### Authentication

The Meta plugin requires a [Meta Model API key](https://dev.meta.ai/).

Set `MODEL_API_KEY` in your `.env` file:

```shell
MODEL_API_KEY=<your-meta-model-api-key>

```

The plugin resolves the key from the `api_key` parameter first, then `MODEL_API_KEY`, then `META_API_KEY`.

### Usage

Pass the model to `AgentSession` as the `llm` parameter. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

```python
from livekit.agents import Agent, AgentSession, function_tool
from livekit.plugins import meta


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a friendly voice assistant.")

    @function_tool
    async def lookup_weather(self, location: str) -> str:
        """Look up the current weather for a location."""
        return "sunny, 70 degrees"


session = AgentSession(
    llm=meta.realtime.RealtimeModel(),
)
await session.start(agent=Assistant(), room=ctx.room)

```

With the default delegation mode, the plugin sends the `lookup_weather` tool's name, description, and parameters to Meta's server. A backend model there decides when to call the tool, your agent runs the tool and sends the result back, and the voice model speaks the answer.

### Parameters

This section describes some of the available parameters.

- **`api_key`** _(string)_ (optional) - Environment: `MODEL_API_KEY`: Meta Model API key. Required if the environment variable isn't set.

- **`model`** _(string)_ (optional) - Default: `muse-realtime-voice-1.0`: Muse Realtime Voice model to use.

- **`voice`** _(string)_ (optional): Voice ID for speech output, such as `rain`, from Meta's voice list. Defaults to the server's default voice. The connection fails if the server doesn't offer the voice.

- **`language`** _(string)_ (optional): Language the voice model replies in, as a language code or name, such as `es`, `pt-BR`, or `japanese`. The plugin adds a line to the instructions that tells the model to reply only in this language. If unset, the model follows the language of the conversation. To change the language later, call `update_options(language=...)` on the model.

Supported languages are English, French, German, Spanish, Portuguese, Italian, Mandarin, Japanese, Korean, Hindi, and Malay.

- **`turn_detection`** _("native_vad" | "manual_endpointing")_ (optional) - Default: `native_vad`: Turn detection mode. With `native_vad`, the server detects the end of each turn. With `manual_endpointing`, your agent ends each turn with `commit_audio()`. A turn with no detected speech isn't committed and gets no reply. The session switches to manual endpointing automatically when the `AgentSession` uses client-side [turn detection](https://docs.livekit.io/agents/logic/turns.md).

- **`endpointing_delay_ms`** _(int)_ (optional): Duration of silence, in milliseconds, before the server ends a turn. Applies to `native_vad` only. Setting it with `manual_endpointing` raises a `ValueError`.

Valid values are `200`, `400`, `600`, `800`, and `1000`.

- **`delegation`** _("auto" | "responses" | "client" | None)_ (optional) - Default: `auto`: Delegation mode for your agent's tools. To learn more, see [Tools and delegation](#delegation).

- **`responses_model`** _(string)_ (optional): Backend model that calls your tools with `responses` delegation. If unset, the server uses its default model. With a direct connection, the server calls the backend model with your Meta API key, and the key needs access to that model.

- **`responses_instructions`** _(string)_ (optional): Instructions for the backend model. Applies to `responses` delegation only. Your agent's instructions go to the voice model, not the backend model.

- **`reasoning_effort`** _("low" | "medium" | "high" | "xhigh" | "max")_ (optional): Reasoning effort for the backend model. Applies to `responses` delegation only.

- **`web_search`** _(bool)_ (optional) - Default: `False`: Whether the backend model can search the web to answer a request. To learn more, see [Web search](#web-search).

- **`backend_description`** _(string)_ (optional): Description of what your service can do, used with `client` delegation. Defaults to the description of your `delegate` tool. The voice model uses it to decide which requests to delegate.

- **`delegation_instructions`** _(string)_ (optional): Your own delegation instructions, sent as is in either delegation mode. Overrides the instructions the plugin or server would otherwise generate.

## Tools and delegation

The voice model doesn't call tools directly. When a request needs a tool, the voice model delegates the request, then speaks the result. Set the `delegation` parameter to one of the values in the following table:

| Value | Behavior |
| --- | --- |
| `responses` | A backend model on Meta's server decides which of your [function tools](https://docs.livekit.io/agents/logic/tools.md) to call. Your agent runs each tool and sends the result back, and the voice model speaks the answer. With a direct connection, the server calls the backend model with your Meta API key. |
| `client` | Your agent's `delegate(request: str)` tool receives the user's latest transcript, sends it to your own service, and returns the answer for the voice model to speak. To learn more, see [Client delegation](#client-delegation). |
| `None` | Turns delegation off. The voice model doesn't call your tools, and the plugin ignores web search. |
| `auto` | Default. Uses `client` delegation when your agent's only tool is `delegate`. Otherwise, uses `responses` delegation when your agent has tools or web search is on, and no delegation when it has neither. |

### Web search

To let the backend model answer from the web, set `web_search=True`. The backend model runs the search itself, without calling your agent. With `auto` delegation, web search turns on `responses` delegation even when your agent has no tools, unless your agent's only tool is `delegate`.

```python
from livekit.agents import AgentSession
from livekit.plugins import meta

session = AgentSession(
    llm=meta.realtime.RealtimeModel(web_search=True),
)

```

Adding `meta.realtime.WebSearch()` to your agent's tools has the same effect. Web search requires `responses` delegation. In any other mode, the plugin ignores it and logs a warning. The plugin also ignores other provider tools and logs a warning.

### Client delegation

The following example uses `client` delegation to send requests to your own service. With `auto` delegation, `client` mode applies because `delegate` is the agent's only tool:

```python
from livekit.agents import Agent, function_tool


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a friendly support assistant.")

    @function_tool
    async def delegate(self, request: str) -> str:
        """Check order status and update shipping addresses."""
        # Send the request to your own service and return its answer
        return await answer_from_service(request)

```

The `delegate` tool takes one `request` string parameter. The tool's description becomes the default `backend_description`. The plugin shortens a result longer than about 1,024 tokens and logs a warning.

## Considerations

Muse Realtime Voice has some differences from other realtime models:

- The agent replies only to speech, not to typed chat messages.
- You can't turn off interruptions. The server stops a reply as soon as the user starts speaking, even when `allow_interruptions=False`.
- Instructions from `generate_reply(instructions=...)` apply to later turns as well as the next reply.

## Additional resources

The following resources provide more information about using Muse Realtime Voice with LiveKit Agents.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Muse Realtime Voice.

- **[Meta STT plugin](https://docs.livekit.io/agents/models/stt/meta.md)**: Use Muse Voice Transcribe for speech-to-text.

---

This document was rendered at 2026-12-24T14:31:38.979Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/meta.md](https://docs.livekit.io/agents/models/realtime/meta.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).