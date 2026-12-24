LiveKit docs › Build Agents › Partner spotlight › Google › Gemini LLM

---

# Google Gemini LLM

> How to use Google Gemini models with LiveKit Agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?llm=google%2Fgemini-4-neon)**: Create a new agent in your browser using google/gemini-4-neon

## Overview

Google Gemini models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Gemini plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#llm).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Gemini models without a separate Google API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| Gemini 3 Flash | `google/gemini-3-flash-preview` | `google` |  |
| Gemini 3.1 Flash Lite | `google/gemini-3.1-flash-lite` | `google` | ✓ |
| Gemini 3.1 Pro | `google/gemini-3.1-pro-preview` | `google` |  |
| Gemini 3.5 Flash | `google/gemini-3.5-flash` | `google` | ✓ |
| Gemini 3.5 Flash Lite | `google/gemini-3.5-flash-lite` | `google` | ✓ |
| Gemini 3.8 Flash | `google/gemini-3.8-flash` | `google` | ✓ |
| Gemini 4 Carbon | `google/gemini-4-carbon` | `google` |  |
| Gemini 4 Hydrogen | `google/gemini-4-hydrogen` | `google` | ✓ |
| Gemini 4 Neon | `google/gemini-4-neon` | `google` |  |
| Gemini Helium | `google/gemini-helium` | `google` |  |
| Gemini 3.7 Flash | `google/gemini-3.7-flash` | `google` **DEPRECATED** (retires January 28, 2027; use `google/gemini-3.8-flash`) | ✓ |
| Gemini 2.0 Flash | `google/gemini-2.0-flash` | `google` **RETIRED** (February 13, 2026; use `google/gemma-4-31b-it`) |  |
| Gemini 2.0 Flash-Lite | `google/gemini-2.0-flash-lite` | `google` **RETIRED** (February 13, 2026; use `google/gemma-4-31b-it`) |  |
| Gemini 2.5 Flash | `google/gemini-2.5-flash` | `google` **RETIRED** (October 20, 2026; use `google/gemma-4-31b-it`) | ✓ |
| Gemini 2.5 Flash-Lite | `google/gemini-2.5-flash-lite` | `google` **RETIRED** (October 20, 2026; use `google/gemma-4-31b-it`) | ✓ |
| Gemini 2.5 Pro | `google/gemini-2.5-pro` | `google` **RETIRED** (October 10, 2026; use `google/gemini-3.8-flash`) | ✓ |
| Gemini 3 Pro | `google/gemini-3-pro-preview` | `google` **RETIRED** (March 9, 2026; use `google/gemini-3.1-pro-preview`) |  |
| Gemini 3.6 Flash | `google/gemini-3.6-flash` | `google` **RETIRED** (November 19, 2026; use `google/gemini-3.8-flash`) | ✓ |
| Gemini 4 Argon | `google/gemini-4-argon` | `google` **RETIRED** (December 15, 2026; use `google/gemini-4-neon`) |  |

> ⚠️ **Retired models**
> 
> A **RETIRED** marker means that provider no longer serves the model. A model that is retired by every listed provider is no longer accessible. Switch to a currently available model.

### Usage

To use Gemini, use the `LLM` class from the `inference` module. You can use this LLM in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="google/gemini-4-neon",
        extra_kwargs={
            "max_completion_tokens": 1000
        }
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({ 
        model: "google/gemini-4-neon", 
        modelOptions: { 
            max_completion_tokens: 1000 
        }
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

```

### Parameters

The following are parameters for configuring Gemini models with LiveKit Inference. For model behavior parameters like `temperature` and `max_completion_tokens`, see [model parameters](#model-parameters).

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`provider`** _(string)_ (optional): Deprecated. Support for provider pinning ends on **March 1, 2027**. Omit `provider` to let LiveKit route requests and use fallback providers. See [provider pinning deprecation](https://docs.livekit.io/agents/models/inference.md#provider-pinning) for migration guidance.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the Gemini Chat Completions API, such as `max_tokens` or `temperature`. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js). For more details about each parameter in the list, see [Inference parameters](https://docs.livekit.io/reference/agents/inference-llm-parameters.md).

> 🔀 **Sampling parameters are ignored for Gemini 3 and later**
> 
> LiveKit Inference drops `temperature` and `top_p` from requests to Gemini 3 and Gemini 4 models.

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| temperature | `float` | `1` | Controls the randomness of the model's output. Valid range: `0`-`2`. Ignored for Gemini 3 and later models. |
| top_p | `float` | `1` | Alternative to `temperature`. Valid range: `0`-`1`. Ignored for Gemini 3 and later models. |
| frequency_penalty | `float` | `0` | Reduces the model's likelihood to repeat tokens that have already appeared. Valid range: `-2.0`-`2.0`. |
| presence_penalty | `float` | `0` | Increases the model's likelihood to introduce new topics. Valid range: `-2.0`-`2.0`. |
| max_completion_tokens | `int` |  | Maximum number of tokens to generate. Also accepted as `max_tokens`. |
| seed | `int` |  | Enables deterministic sampling. The system makes a best effort to return the same result for identical requests. |
| stop | `str | list[str]` |  | Sequences that stop generation. |
| tool_choice | `ToolChoice | Literal['auto', 'required', 'none']` | `"auto"` | Controls how the model uses tools. |
| reasoning_effort | `"minimal" | "low" | "medium" | "high" | "xhigh"` |  | Controls thinking depth. Maps to a thinking token budget on Gemini 2.5 models and to a thinking level on Gemini 3 and Gemini 4 models. Only supported by thinking-capable models. Accepted values vary by model. To learn more, see [Thinking](https://ai.google.dev/gemini-api/docs/thinking) in the Gemini API documentation. |

Gemini 4 models can split a long response across several requests. LiveKit Inference returns only the first part, which ends with the finish reason `length`. The [plugin](#gemini-4) requests the remaining parts automatically.

### String descriptors

As a shortcut, you can also pass a [model ID](#inference) directly to the `llm` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="google/gemini-4-neon",
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "google/gemini-4-neon",
    // ... tts, stt, vad, turnHandling, etc.
});

```

## Plugin

LiveKit's plugin support for Google lets you connect directly to Google's Gemini API with your own API key.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin from PyPI:

**Python**:

```shell
uv add "livekit-agents[google]~=1.9.6"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-google@1.x

```

### Authentication

The Google plugin requires authentication based on your chosen service:

- For Vertex AI, you must set the `GOOGLE_APPLICATION_CREDENTIALS` environment variable to the path of the service account key file. For more information about mounting files as secrets when deploying to LiveKit Cloud, see [File-mounted secrets](https://docs.livekit.io/deploy/agents/secrets.md#file-mounted-secrets).
- For Google Gemini API, set the `GOOGLE_API_KEY` environment variable.

### Usage

Use Gemini within an `AgentSession` or as a standalone LLM service. For example, you can use this LLM in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import google

session = AgentSession(
    llm=google.LLM(
        model="gemini-4-neon",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
    llm: new google.LLM({
        model: "gemini-4-neon",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/google/index.html#livekit.plugins.google.LLM).

- **`model`** _(ChatModels | str)_ (optional) - Default: `gemini-3.8-flash`: ID of the model to use. For a full list, see [Gemini models](https://ai.google.dev/gemini-api/docs/models/gemini).

In Node.js this parameter is required.

- **`api_key`** _(str)_ (optional) - Environment: `GOOGLE_API_KEY`: API key for Google Gemini API. In Node.js this parameter is called 'apiKey'.

- **`vertexai`** _(bool)_ (optional) - Default: `false`: True to use [Vertex AI](https://cloud.google.com/vertex-ai); false to use [Google AI](https://cloud.google.com/ai-platform/docs).

- **`project`** _(str)_ (optional) - Environment: `GOOGLE_CLOUD_PROJECT`: Google Cloud project to use (only if using Vertex AI). Required if using Vertex AI and the environment variable isn't set.

- **`location`** _(str)_ (optional) - Default: `` - Environment: `GOOGLE_CLOUD_LOCATION`: Google Cloud location to use (only if using Vertex AI). Required if using Vertex AI and the environment variable isn't set.

- **`temperature`** _(float)_ (optional): Sampling temperature that controls the randomness of the model's output. Higher values make the output more random, while lower values make it more focused and deterministic. Range of valid values can vary by model.

Valid values are between `0` and `2`. Ignored for [Gemini 4 models](#gemini-4). To learn more, see [`generationConfig.temperature`](https://ai.google.dev/api/generate-content#generationconfig) in the Gemini API reference.

- **`thinking_config`** _(ThinkingConfig)_ (optional): Configuration for the model's thinking mode, if supported.

Gemini 2.5 models accept a `thinkingBudget` integer (token budget for reasoning). Set to `0` to disable thinking, `-1` for dynamic thinking, or a value up to the model's maximum (24576 for Flash). Thinking can't be disabled on Gemini 2.5 Pro.

Gemini 3 models use `thinkingLevel` instead, with values `"minimal"`, `"low"`, `"medium"`, or `"high"`. Gemini 4 models also use `thinkingLevel`. For more information, see [Thinking](https://ai.google.dev/gemini-api/docs/thinking) in the Gemini API documentation. For the full type definition, see [`ThinkingConfig`](https://cloud.google.com/vertex-ai/generative-ai/docs/reference/rest/v1/GenerationConfig#ThinkingConfig) in the Vertex AI API reference.

For a usage example, see [Configure thinking](#thinking). In Node.js this parameter is called `thinkingConfig`.

- **`service_tier`** _(ServiceTier | "unspecified" | "flex" | "standard" | "priority")_ (optional): Service tier to use for the request. Routes the call to a specific Google API capacity and billing tier.

In Node.js this parameter is called `serviceTier`.

- **`top_p`** _(float)_ (optional): Nucleus sampling probability. The model considers tokens whose cumulative probability mass is below this value. Use as an alternative to `temperature` for controlling output randomness. Valid values are between `0` and `1`. The default varies by model. Ignored for [Gemini 4 models](#gemini-4).

In Node.js this parameter is called `topP`.

- **`media_resolution`** _(MediaResolution | Literal['MEDIA_RESOLUTION_UNSPECIFIED', 'MEDIA_RESOLUTION_LOW', 'MEDIA_RESOLUTION_MEDIUM', 'MEDIA_RESOLUTION_HIGH'])_ (optional): Token budget for image inputs. Lower values cut token cost in exchange for less visual detail. Especially relevant on Gemini 3 models, which default to a much larger per-image budget than 2.5. For exact token counts per model, see [Media resolution](https://ai.google.dev/gemini-api/docs/media-resolution).

In Node.js this parameter is called `mediaResolution`.

- **`cached_content`** _(str)_ (optional): Resource name of an explicit [context cache](#context-caching) to attach to every request from this LLM instance. Works with both the Gemini Developer API and Vertex AI.

For required setup and additional details, see [Context caching](#context-caching). In Node.js this parameter is called `cachedContent`.

### Configure thinking

Gemini 3 models use `thinkingLevel` to control reasoning depth. The following example uses Gemini 3 Flash with `thinkingLevel` set to `"medium"`. You can pass `thinking_config` as a plain dict in Python or a plain object in Node.js — no extra import required.

**Python**:

```python
from livekit.plugins import google

session = AgentSession(
    llm=google.LLM(
        model="gemini-3-flash-preview",
        thinking_config={
            "thinking_level": "medium",
        },
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
    llm: new google.LLM({
        model: "gemini-3-flash-preview",
        thinkingConfig: {
            thinkingLevel: "medium",
        },
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

```

For Gemini 2.5 models, use `thinking_budget` (Python) or `thinkingBudget` (Node.js) with an integer token budget instead.

### Gemini 4 models

The Gemini 4 family includes `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, and `gemini-helium`. All of them are also available through [LiveKit Inference](#inference) with the `google/` prefix.

Gemini 4 models handle requests differently from earlier Gemini models. The plugin applies the same handling to every Gemini 4 model and adjusts each request for you as described in this section.

The model ignores sampling parameters, so the plugin drops `temperature`, `top_p`, and `top_k` from the request, including values passed through `extra_kwargs`. In Node.js these are `temperature`, `topP`, and `topK`.

Thinking uses `thinking_level`, as on Gemini 3, and the plugin ignores `thinking_budget`. Unlike Gemini 3, the plugin doesn't set a default level, so the model's own default applies. Gemini Helium also accepts `minimal`. For the accepted levels, see [Thinking](https://ai.google.dev/gemini-api/docs/thinking) in the Gemini API documentation.

Thinking tokens count toward `max_output_tokens` (`maxOutputTokens` in Node.js). If you don't set a limit, the plugin sets it to `32768`. If you set a lower limit, the plugin keeps your value, but the model can use the whole limit on thinking and end the turn without a reply.

Gemini 4 can split a long response across several requests. The plugin requests each remaining part automatically, up to 32 requests per turn. If a response reaches the limit that the plugin set, the plugin doubles the limit and continues, up to what the prompt leaves of the model's 1,000,000-token context window. If a response reaches a limit you set, the response ends at that limit. Because the plugin handles continuation itself, it ignores the `automatic_continuation` setting (`automaticContinuation` in Node.js) from the Google Gen AI SDK.

Long reasoning turns can run for several minutes, so the plugin raises the request timeout to at least 20 minutes. To use a different timeout, set `timeout` in `http_options` (`httpOptions` in Node.js).

Gemini 4 rejects a conversation whose first turn is a function call. This can happen when a reply started with `generate_reply()` is interrupted before any text is kept. In Python, the plugin adds a placeholder user turn before the function call so the request succeeds.

The Node.js plugin handles Gemini Helium like a Gemini 2.5 model. It ignores `thinkingLevel` and raises an error for `xhigh`. In Node.js, use Gemini Helium through [LiveKit Inference](#inference).

### Context caching

Attach an explicit Gemini [context cache](https://ai.google.dev/gemini-api/docs/caching) to reuse a large static prefix, such as a long system prompt or shared documents, across many requests, lowering the input token cost. The prefix must meet Gemini's minimum cache size, which varies by model. Set the `cached_content` parameter (`cachedContent` in Node.js) to the resource name of a cache you've already created:

**Python**:

```python
from google import genai
from google.genai import types
from livekit.plugins import google

# Load the large static context you want to reuse across requests.
with open("knowledge_base.md") as f:
    knowledge_base = f.read()

# Create the cache once.
# The create() method returns a CachedContent object. Pass its server-assigned `name`
# (such as "cachedContents/abc123") to the plugin.
client = genai.Client()
cache = client.caches.create(
    model="gemini-3.5-flash",
    config=types.CreateCachedContentConfig(
        system_instruction="You are a support agent. Answer using the knowledge base.",
        contents=[knowledge_base],
        ttl="3600s",  # cache expires one hour after creation
    ),
)

session = AgentSession(
    llm=google.LLM(model="gemini-3.5-flash", cached_content=cache.name),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { readFile } from 'node:fs/promises';
import { GoogleGenAI } from '@google/genai';
import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

// Load the large static context you want to reuse across requests.
const knowledgeBase = await readFile('knowledge_base.md', 'utf-8');

// Create the cache once.
// The create() method returns a CachedContent object. Pass its server-assigned `name`
// (such as "cachedContents/abc123") to the plugin.
const client = new GoogleGenAI({});
const cache = await client.caches.create({
  model: 'gemini-3.5-flash',
  config: {
    systemInstruction: 'You are a support agent. Answer using the knowledge base.',
    contents: [knowledgeBase],
    ttl: '3600s', // cache expires one hour after creation
  },
});

const session = new voice.AgentSession({
  llm: new google.LLM({ model: 'gemini-3.5-flash', cachedContent: cache.name }),
  // ... tts, stt, vad, turnHandling, etc.
});

```

Your app owns the cache lifecycle: create the cache, refresh its TTL, and delete it when you're done. The plugin only attaches the reference.

> 🔥 **Cached requests omit instructions and tools**
> 
> When you set the `cached_content` parameter (`cachedContent` in Node.js), the plugin doesn't send the `system_instruction`, `tools`, or `tool_config` fields on the request, because Gemini rejects requests that combine those fields with a cache. In Node.js these fields are `systemInstruction`, `tools`, and `toolConfig`. Put whatever the model needs, such as the system prompt and tool schemas, in the cache itself.

### Provider tools

Google Gemini supports the following [provider tools](https://docs.livekit.io/agents/logic/tools.md#provider-tools) that enable the model to use built-in capabilities executed on the model server.

| Tool | Description | Python parameters |
| --- | --- | --- |
| `GoogleSearch` | Search Google for up-to-date information. | `exclude_domains`, `blocking_confidence`, `time_range_filter` |
| `GoogleMaps` | Search for places and businesses using Google Maps. | `auth_config`, `enable_widget` |
| `URLContext` | Provide context from URLs. | None |
| `FileSearch` | Search file stores. | `file_search_store_names` (required), `top_k`, `metadata_filter` |
| `ToolCodeExecution` | Execute code snippets. | None |

Node.js exposes `google.GoogleSearch`, `google.GoogleMaps`, `google.URLContext`, `google.FileSearch`, `google.ToolCodeExecution`, and `google.VertexRAGRetrieval`.

Provider tools work alongside the function tools defined in your agent's codebase on the Gemini Live API and on Gemini 3 and Gemini 4 models with the Gemini Developer API. Gemini 2.x models and all models on Vertex AI accept only one kind of tool per request: if you pass both, the plugin keeps the function tools and drops the provider tools with a warning. For more information, see Google's guide to [combining built-in tools with function declarations](https://ai.google.dev/gemini-api/docs/tool-combination).

**Python**:

```python
from livekit.plugins import google

agent = MyAgent(
    llm=google.LLM(model="gemini-3.5-flash"),
    tools=[google.tools.GoogleSearch()],  # replace with any supported provider tool
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  llm: new google.LLM({ model: 'gemini-3.5-flash' }),
  tools: [new google.GoogleSearch()],
});

```

To combine a provider tool with a function tool, use a Gemini 3 or Gemini 4 model on the Gemini Developer API and give the agent both kinds of tool:

**Python**:

```python
from livekit.agents import Agent, RunContext, function_tool
from livekit.plugins import google


class MyAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful assistant.",
            llm=google.LLM(model="gemini-3-flash-preview"),
            tools=[google.tools.GoogleSearch()],
        )

    @function_tool()
    async def get_weather(self, context: RunContext, location: str) -> str:
        """Look up the current weather for a location.

        Args:
            location: The location to look up weather information for.
        """
        return f"The weather in {location} is sunny."

```

---

**Node.js**:

```typescript
import { voice, llm } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';
import { z } from 'zod';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  llm: new google.LLM({ model: 'gemini-3-flash-preview' }),
  tools: [
    new google.GoogleSearch(),
    llm.tool({
      name: 'getWeather',
      description: 'Look up the current weather for a location.',
      parameters: z.object({
        location: z.string().describe('The location to look up weather information for.'),
      }),
      execute: async ({ location }) => {
        return `The weather in ${location} is sunny.`;
      },
    }),
  ],
});

```

## Additional resources

The following resources provide more information about using Google Gemini with LiveKit Agents.

- **[Gemini docs](https://ai.google.dev/gemini-api/docs/models/gemini)**: Google Gemini documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Google Gemini.

- **[Google AI ecosystem guide](https://docs.livekit.io/agents/integrations/google.md)**: Overview of the entire Google AI and LiveKit Agents integration.

---

This document was rendered at 2026-12-24T14:31:37.998Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/llm/gemini.md](https://docs.livekit.io/agents/models/llm/gemini.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).