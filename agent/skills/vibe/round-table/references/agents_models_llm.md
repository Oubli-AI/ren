LiveKit docs › Build Agents › Models › LLM › Overview

---

# Large language models (LLM) overview

> Conversational intelligence for your voice agents.

## Overview

The core reasoning, response, and orchestration of your voice agent is powered by an LLM. You can choose between a variety of models to balance performance, accuracy, and cost. In a voice agent, your LLM receives a transcript of the user's speech from an [STT](https://docs.livekit.io/agents/models/stt.md) model, and produces a text response which is turned into speech by a [TTS](https://docs.livekit.io/agents/models/tts.md) model.

You can choose a model served through LiveKit Inference, included with LiveKit Cloud. With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you prefer to manage billing and rate limits yourself, or need access to a provider not currently available through LiveKit Inference.

### LiveKit Inference

The following models are available in [LiveKit Inference](https://docs.livekit.io/agents/models.md#inference). Refer to the guide for each model for more details on additional configuration options.

> ℹ️ **Recommended for voice agents**
> 
> [Gemma 4 31B](https://docs.livekit.io/agents/models/llm/livekit.md) is the recommended default LLM. It's a latency-optimized, open-weight model served on LiveKit's infrastructure.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [Hosted by LiveKit](https://docs.livekit.io/agents/models/llm/livekit.md)

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| Gemma 4 31B | `google/gemma-4-31b-it` | `livekit` | ✓ |

#### [DeepSeek](https://docs.livekit.io/agents/models/llm/deepseek.md)

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| DeepSeek-V4.1 Flash 1017 | `deepseek-ai/deepseek-v4.1-flash-1017` | `baseten` |  |
| DeepSeek-V3 | `deepseek-ai/deepseek-v3` | `baseten` **RETIRED** (May 1, 2026; use `openai/gpt-oss-120b`) |  |
| DeepSeek-V3.1 | `deepseek-ai/deepseek-v3.1` | `baseten` **RETIRED** (June 17, 2026; use `deepseek-ai/deepseek-v4-pro`) |  |
| DeepSeek-V3.2 | `deepseek-ai/deepseek-v3.2` | `deepseek` **RETIRED** (March 7, 2026) |  |
| DeepSeek-V4 Pro | `deepseek-ai/deepseek-v4-pro` | `vercel` **RETIRED** (December 18, 2026) |  |
| DeepSeek-V4.1 Flash | `deepseek-ai/deepseek-v4.1-flash` | `baseten` **RETIRED** (December 18, 2026; use `deepseek-ai/deepseek-v4.1-flash-1017`) |  |

#### [Gemini](https://docs.livekit.io/agents/models/llm/gemini.md)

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

#### [Meta](https://docs.livekit.io/agents/models/llm/meta.md)

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| Muse Ember 1.1 | `meta/muse-ember-1.1` | `meta` |  |
| Muse Spark 1.3 | `meta/muse-spark-1.3` | `meta` |  |
| Muse Wonder 1.0 | `meta/muse-wonder-1.0` | `meta` |  |

#### [Kimi](https://docs.livekit.io/agents/models/llm/kimi.md)

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| Kimi K2.6 | `moonshotai/kimi-k2.6` | `vercel` |  |
| Kimi K2 Instruct | `moonshotai/kimi-k2-instruct` | `baseten` **RETIRED** (March 7, 2026) |  |
| Kimi K2.5 | `moonshotai/kimi-k2.5` | `baseten` **RETIRED** (July 23, 2026; use `moonshotai/kimi-k2.6`) |  |

#### [OpenAI](https://docs.livekit.io/agents/models/llm/openai.md)

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| ChatGPT Latest | `openai/chat-latest` | `azure`; `openai` |  |
| GPT-5.2 | `openai/gpt-5.2` | `azure`; `openai` | ✓ |
| GPT-5.4 | `openai/gpt-5.4` | `azure`; `openai` | ✓ |
| GPT-5.4 mini | `openai/gpt-5.4-mini` | `azure`; `openai` | ✓ |
| GPT-5.5 | `openai/gpt-5.5` | `azure`; `openai` | ✓ |
| GPT-5.6 Luna | `openai/gpt-5.6-luna` | `azure`; `openai` | ✓ |
| GPT-5.6 Sol | `openai/gpt-5.6-sol` | `azure`; `openai` | ✓ |
| GPT-5.6 Terra | `openai/gpt-5.6-terra` | `azure`; `openai` | ✓ |
| GPT-6 Luna | `openai/gpt-6-luna` | `azure`; `openai` | ✓ |
| GPT-6 Sol | `openai/gpt-6-sol` | `azure`; `openai` | ✓ |
| GPT-6.1 Sol | `openai/gpt-6.1-sol` | `azure`; `openai` | ✓ |
| GPT-6.1 Terra | `openai/gpt-6.1-terra` | `azure`; `openai` | ✓ |
| GPT-6.2 Astra | `openai/gpt-6.2-astra` | `azure`; `openai` | ✓ |
| GPT-6.2 Sol | `openai/gpt-6.2-sol` | `azure`; `openai` | ✓ |
| GPT-6.3 Astra | `openai/gpt-6.3-astra` | `openai` | ✓ |
| GPT-4.1 | `openai/gpt-4.1` | `azure` **DEPRECATED** (retires April 14, 2027; use `google/gemma-4-31b-it`); `openai` **DEPRECATED** (retires January 14, 2027; use `google/gemma-4-31b-it`) | ✓ |
| GPT-4.1 mini | `openai/gpt-4.1-mini` | `azure` **DEPRECATED** (retires April 14, 2027; use `google/gemma-4-31b-it`); `openai` **DEPRECATED** (retires January 14, 2027; use `google/gemma-4-31b-it`) | ✓ |
| GPT-4.1 nano | `openai/gpt-4.1-nano` | `azure` **DEPRECATED** (retires April 14, 2027; use `google/gemma-4-31b-it`); `openai` **DEPRECATED** (retires January 14, 2027; use `google/gemma-4-31b-it`) | ✓ |
| GPT-4o | `openai/gpt-4o` | `azure` **DEPRECATED** (retires April 14, 2027; use `google/gemma-4-31b-it`); `openai` **DEPRECATED** (retires January 14, 2027; use `google/gemma-4-31b-it`) | ✓ |
| GPT-4o mini | `openai/gpt-4o-mini` | `azure` **DEPRECATED** (retires April 14, 2027; use `google/gemma-4-31b-it`); `openai` **DEPRECATED** (retires January 14, 2027; use `google/gemma-4-31b-it`) | ✓ |
| GPT-5 | `openai/gpt-5` | `azure` **DEPRECATED** (retires February 9, 2027; use `openai/gpt-6.2-sol`); `openai` **RETIRED** (December 11, 2026; use `openai/gpt-6-sol`) | ✓ |
| GPT-5 mini | `openai/gpt-5-mini` | `azure` **DEPRECATED** (retires July 13, 2027; use `openai/gpt-6.1-terra`); `openai` **RETIRED** (December 11, 2026; use `google/gemma-4-31b-it`) | ✓ |
| GPT-5 nano | `openai/gpt-5-nano` | `azure` **DEPRECATED** (retires February 9, 2027; use `openai/gpt-6-luna`); `openai` **RETIRED** (December 11, 2026; use `google/gemma-4-31b-it`) | ✓ |
| GPT-5.1 | `openai/gpt-5.1` | `azure` **DEPRECATED** (retires April 1, 2027; use `openai/gpt-6-sol`); `openai` **DEPRECATED** (retires April 1, 2027; use `openai/gpt-6-sol`) | ✓ |
| GPT-5.4 nano | `openai/gpt-5.4-nano` | `azure` **DEPRECATED** (retires April 1, 2027; use `openai/gpt-6-luna`); `openai` **DEPRECATED** (retires April 1, 2027; use `openai/gpt-6-luna`) | ✓ |
| GPT-5.1 Chat | `openai/gpt-5.1-chat-latest` | `azure` **RETIRED** (June 19, 2026; use `openai/chat-latest`); `openai` **RETIRED** (July 23, 2026; use `openai/chat-latest`) |  |
| GPT-5.2 Chat | `openai/gpt-5.2-chat-latest` | `azure` **RETIRED** (June 19, 2026; use `openai/chat-latest`); `openai` **RETIRED** (August 10, 2026; use `openai/chat-latest`) |  |
| GPT-5.3 Chat | `openai/gpt-5.3-chat-latest` | `azure` **RETIRED** (June 19, 2026; use `openai/gpt-6-sol`); `openai` **RETIRED** (August 10, 2026; use `openai/gpt-6-sol`) |  |
| GPT OSS 120B | `openai/gpt-oss-120b` | `baseten` **RETIRED** (December 18, 2026); `groq` **RETIRED** (December 18, 2026) |  |

#### [SpaceXAI](https://docs.livekit.io/agents/models/llm/spacexai.md)

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| Grok 4.20 | `xai/grok-4.20-0309-non-reasoning` | `xai` |  |
| Grok 4.20 Reasoning | `xai/grok-4.20-0309-reasoning` | `xai` |  |
| Grok 4.20 Multi-Agent | `xai/grok-4.20-multi-agent-0309` | `xai` |  |
| Grok 4.3 | `xai/grok-4.3` | `xai` |  |
| Grok 4.5 | `xai/grok-4.5` | `xai` |  |
| Grok 4.6 | `xai/grok-4.6` | `xai` |  |
| Grok 4.7 | `xai/grok-4.7` | `xai` |  |
| Grok 4.1 Fast | `xai/grok-4-1-fast-non-reasoning` | `xai` **RETIRED** (August 15, 2026; use `xai/grok-4.3`) |  |
| Grok 4.1 Fast Reasoning | `xai/grok-4-1-fast-reasoning` | `xai` **RETIRED** (August 15, 2026; use `xai/grok-4.3`) |  |

> ⚠️ **Retired models**
> 
> A **RETIRED** marker means that provider no longer serves the model. A model that is retired by every listed provider is no longer accessible. Switch to a currently available model.

### Plugins

The LiveKit Agents framework also includes a variety of open source [plugins](https://docs.livekit.io/agents/models.md#plugins) for a wide range of LLM providers. Plugins are especially useful if you need custom or fine-tuned models. These plugins require authentication with the provider yourself, usually via an API key. You are responsible for setting up your own account and managing your own billing and credentials. The plugins are listed below, along with their availability for Python or Node.js.

| Provider | Python | Node.js |
| -------- | ------ | ------- |
| [Amazon Bedrock](https://docs.livekit.io/agents/models/llm/aws.md) | ✓ | — |
| [Anthropic](https://docs.livekit.io/agents/models/llm/anthropic.md) | ✓ | ✓ |
| [Baseten](https://docs.livekit.io/agents/models/llm/baseten.md) | ✓ | — |
| [Google Gemini](https://docs.livekit.io/agents/models/llm/gemini.md) | ✓ | ✓ |
| [Groq](https://docs.livekit.io/agents/models/llm/groq.md) | ✓ | ✓ |
| [LangChain](https://docs.livekit.io/agents/models/llm/langchain.md) | ✓ | — |
| [Mistral AI](https://docs.livekit.io/agents/models/llm/mistralai.md) | ✓ | ✓ |
| [Sarvam](https://docs.livekit.io/agents/models/llm/sarvam.md) | ✓ | — |
| [OpenAI](https://docs.livekit.io/agents/models/llm/openai.md) | ✓ | ✓ |
| [Azure OpenAI](https://docs.livekit.io/agents/models/llm/azure-openai.md) | ✓ | ✓ |
| [Cerebras](https://docs.livekit.io/agents/models/llm/cerebras.md) | ✓ | ✓ |
| [DeepSeek](https://docs.livekit.io/agents/models/llm/deepseek.md) | ✓ | ✓ |
| [Fireworks](https://docs.livekit.io/agents/models/llm/fireworks.md) | ✓ | ✓ |
| [Letta](https://docs.livekit.io/agents/models/llm/letta.md) | ✓ | — |
| [Ollama](https://docs.livekit.io/agents/models/llm/ollama.md) | ✓ | ✓ |
| [OpenRouter](https://docs.livekit.io/agents/models/llm/openrouter.md) | ✓ | — |
| [OVHCloud](https://docs.livekit.io/agents/models/llm/ovhcloud.md) | ✓ | ✓ |
| [Perplexity](https://docs.livekit.io/agents/models/llm/perplexity.md) | ✓ | ✓ |
| [SpaceXAI](https://docs.livekit.io/agents/models/llm/spacexai.md) | ✓ | ✓ |
| [Telnyx](https://docs.livekit.io/agents/models/llm/telnyx.md) | ✓ | ✓ |
| [Together AI](https://docs.livekit.io/agents/models/llm/together.md) | ✓ | ✓ |
| [VLM Run](https://docs.livekit.io/agents/models/llm/vlmrun.md) | ✓ | ✓ |

Have another provider in mind? LiveKit is open source and welcomes [new plugin contributions](https://docs.livekit.io/agents/models/contributing.md).

## Usage

To set up an LLM in an `AgentSession`, provide the model ID to the `llm` argument. LiveKit Inference manages the connection to the model automatically. Consult the [models list](#inference) for available models.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(model="google/gemma-4-31b-it"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({ model: "google/gemma-4-31b-it" }),
});

```

### Model parameters

The `LLM` class from the `inference` module lets you configure additional model parameters via `extra_kwargs` (Python) or `modelOptions` (Node.js). For the full parameter reference, see [Inference LLM parameters](https://docs.livekit.io/reference/agents/inference-llm-parameters.md) or your [model's](#inference) documentation. These options can also be [updated at runtime](https://docs.livekit.io/reference/agents/inference-llm-parameters.md#updating-options-at-runtime) without rebuilding the LLM.

## Advanced features

The following sections cover more advanced topics common to all LLM providers. For more detailed reference on individual provider configuration, consult the model reference or plugin documentation for that provider.

### Custom LLM

To create an entirely custom LLM, implement the [LLM node](https://docs.livekit.io/agents/build/nodes.md#llm_node) in your agent.

### Standalone usage

You can use an `LLM` instance as a standalone component with its streaming interface. It expects a [`ChatContext`](https://docs.livekit.io/agents/logic/chat-context.md) object, which contains the conversation history. The return value is a stream of `ChatChunk` objects. This interface is the same across all LLM providers, regardless of their underlying API design:

```python
from livekit.agents import ChatContext
from livekit.plugins import openai

# Use Responses API (recommended for direct OpenAI usage)
llm = openai.responses.LLM(model="gpt-4o-mini")

chat_ctx = ChatContext()
chat_ctx.add_message(role="user", content="Hello, this is a test message!")

async with llm.chat(chat_ctx=chat_ctx) as stream:
    async for chunk in stream:
        print("Received chunk:", chunk.delta)

```

#### Collecting the response

Available in:
- [x] Node.js
- [x] Python

`LLMStream` provides a `collect()` convenience method that awaits the full response and returns a `CollectedResponse` with `text`, `tool_calls` (`toolCalls` in Node.js), `usage`, and `extra` fields. It's useful for background tasks, pre-processing, or any workflow that needs LLM output outside of the voice pipeline, for example, [summarizing conversation history before a handoff](https://docs.livekit.io/agents/logic/agents-handoffs.md#summarizing-context).

The following example shows how to collect a full response and execute any tool calls it contains:

**Python**:

```python
import asyncio

from dotenv import load_dotenv
from livekit.agents import function_tool, inference, llm 

load_dotenv(".env.local")

my_llm = inference.LLM(model="google/gemma-4-31b-it")


@function_tool
async def get_weather(location: str) -> str:
    """Get the current weather for a location.

    Args:
        location: The city name to get weather for.
    """ 
    print(f"  [tool called] get_weather(location={location!r})")
    return f"The weather in {location} is sunny and 72°F."


async def main() -> None:
    tools = [get_weather]
    tool_ctx = llm.ToolContext(tools)

    chat_ctx = llm.ChatContext()
    chat_ctx.add_message(role="system", content="You are a helpful assistant.")
    chat_ctx.add_message(role="user", content="What's the weather in San Francisco?")

    # First LLM call — expect a tool call
    response = await my_llm.chat(chat_ctx=chat_ctx, tools=tools).collect()
    print(f"text: {response.text!r}")
    print(f"tool_calls: {response.tool_calls}")

    # Execute each tool call and add results to context
    for tc in response.tool_calls:
        result = await llm.execute_function_call(tc, tool_ctx)
        chat_ctx.insert(result.fnc_call)
        if result.fnc_call_out:
            chat_ctx.insert(result.fnc_call_out)

    # Second LLM call — expect a final text response
    final = await my_llm.chat(chat_ctx=chat_ctx, tools=tools).collect()
    print(f"final: {final.text!r}")


if __name__ == "__main__":
    asyncio.run(main())

```

---

**Node.js**:

```typescript
import { inference, llm } from '@livekit/agents';
import { z } from 'zod';

const myLlm = new inference.LLM({ model: 'google/gemma-4-31b-it' });

const getWeather = llm.tool({
  name: 'getWeather',
  description: 'Get the current weather for a location.',
  parameters: z.object({
    location: z.string().describe('The city name to get weather for.'),
  }),
  execute: async ({ location }) => `The weather in ${location} is sunny and 72°F.`,
});

const toolCtx = new llm.ToolContext([getWeather]);

const chatCtx = new llm.ChatContext();
chatCtx.addMessage({ role: 'system', content: 'You are a helpful assistant.' });
chatCtx.addMessage({ role: 'user', content: "What's the weather in San Francisco?" });

// First LLM call — expect a tool call
const response = await myLlm.chat({ chatCtx, toolCtx }).collect();
console.log('text:', response.text);
console.log('toolCalls:', response.toolCalls);

// Execute each tool call and add the call and its result to the context
for (const toolCall of response.toolCalls) {
  chatCtx.insert(toolCall);
  chatCtx.insert(await llm.executeToolCall(toolCall, toolCtx));
}

// Second LLM call — expect a final text response
const final = await myLlm.chat({ chatCtx, toolCtx }).collect();
console.log('final:', final.text);

```

### Vision

LiveKit Agents supports image input from URL or from [realtime video frames](https://docs.livekit.io/transport/media.md). Consult your model provider for details on compatible image types, external URL support, and other constraints. For more information, see [Images](https://docs.livekit.io/agents/multimodality/vision/images.md).

## Additional resources

The following resources cover related topics that may be useful for your application.

- **[Workflows](https://docs.livekit.io/agents/logic/workflows.md)**: How to model repeatable, accurate tasks with multiple agents.

- **[Tool definition and usage](https://docs.livekit.io/agents/build/tools.md)**: Let your agents call external tools and more.

- **[Inference pricing](https://livekit.com/pricing/inference)**: The latest pricing information for all models in LiveKit Inference.

- **[Realtime models](https://docs.livekit.io/agents/models/realtime.md)**: Realtime models like OpenAI GPT Realtime, OpenAI GPT-Live, and SpaceXAI Grok Voice.

---

This document was rendered at 2026-12-24T14:31:37.645Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/llm.md](https://docs.livekit.io/agents/models/llm.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).