
## LiveKit Inference

## Overview

![Overview showing LiveKit Inference serving STT, LLM, TTS, and realtime models for a voice agent.](/images/agents/inference.svg)

LiveKit Inference provides access to many of the best models and providers for voice agents, including STT, LLM, TTS, and realtime models from OpenAI, Google, AssemblyAI, Deepgram, Cartesia, Fish Audio, Inworld, and more. LiveKit Inference is included with LiveKit Cloud and doesn't require additional plugins. It's [zero data retention](#zero-data-retention) by default. Your prompts, audio, and model outputs are never stored or used to train models. To learn more about supported models and configuration options, see the [LLM](https://docs.livekit.io/agents/models/llm.md), [STT](https://docs.livekit.io/agents/models/stt.md), [TTS](https://docs.livekit.io/agents/models/tts.md), and [realtime](https://docs.livekit.io/agents/models/realtime.md) topics.

By default, LiveKit Inference routes requests to model providers without regional restrictions. To restrict requests to models served from your project's data region, such as for EU data residency, enable [region restriction](#region-restriction). For Python agents that run outside LiveKit Cloud, [restrict each model](#restrict-in-code) in your agent code instead.

To learn more about LiveKit Inference, see the blog post [Introducing LiveKit Inference: A unified model interface for voice AI](https://blog.livekit.io/introducing-livekit-inference/).

For LiveKit Inference models, use the `inference` module classes in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/flux-general",
        language="en"
    ),
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
    ),
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="fa4c9eb3dccc4806b382b40d61c6b10a",
    ),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "deepgram/flux-general",
        language: "en"
    }),
    llm: new inference.LLM({
        model: "google/gemma-4-31b-it",
    }),
    tts: new inference.TTS({
        model: "fishaudio/s3-pro",
        voice: "fa4c9eb3dccc4806b382b40d61c6b10a",
    }),
});

```

## String descriptors

As a shortcut, you can pass a model descriptor string directly instead of using the inference classes. This is a convenient way to get started quickly.

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    stt="assemblyai/assemblyai-stt-3-7-realtime-agent",
    llm="google/gemma-4-31b-it",
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "assemblyai/assemblyai-stt-3-7-realtime-agent",
    llm: "google/gemma-4-31b-it",
    tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
});

```

For detailed parameter references and model-specific options, see the individual model guides for [LLM](https://docs.livekit.io/agents/models/llm.md), [STT](https://docs.livekit.io/agents/models/stt.md), and [TTS](https://docs.livekit.io/agents/models/tts.md).

## Provider pinning deprecation

> 🔥 **Support ends on March 1, 2027**
> 
> Provider pinning is deprecated. Support for the `provider` option in LiveKit Inference LLM, Responses, realtime, and duplex APIs ends on **March 1, 2027**.

Pinning restricts requests to one host and prevents fallback to other hosts serving the same model. Remove the `provider` argument in Python or the `provider` option in Node.js to let LiveKit route requests and use fallback providers. If you call the inference endpoint directly, remove the `X-LiveKit-Inference-Provider` header.

Keep the full model ID, including its provider prefix. For example, change `inference.LLM(model="openai/gpt-6-sol", provider="azure")` to `inference.LLM(model="openai/gpt-6-sol")`. In Node.js, change `new inference.LLM({ model: "openai/gpt-6-sol", provider: "azure" })` to `new inference.LLM({ model: "openai/gpt-6-sol" })`.

If your application requires a specific host, use that provider's plugin with your own credentials. For geographic requirements, configure [region restriction](#region-restriction).

## Authentication

LiveKit Inference uses your LiveKit Cloud credentials. You don't need a separate API key for each model provider. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly to an inference class. In Node.js, these parameters are `apiKey` and `apiSecret`.

## Zero data retention

LiveKit Inference is zero data retention (ZDR) by default. Your prompts, audio, and model outputs pass through only to generate a response. Neither LiveKit nor the underlying model providers log, store, or train on your data. This applies to every LLM, STT, TTS, and realtime model, on every plan, with no configuration required.

> ℹ️ **What zero data retention covers**
> 
> Zero data retention applies to the data you send to model providers through LiveKit Inference. It's separate from [agent observability](https://docs.livekit.io/testing/observability/insights.md), which you can enable to retain session data in LiveKit Cloud, and from [custom voices](https://docs.livekit.io/agents/models/tts.md#custom), which store the voice sample you provide so you can reuse the clone across providers.

## Region restriction

By default, LiveKit Inference can route requests to a model provider in any region. To keep inference requests within your project's [data region](https://docs.livekit.io/deploy/admin/regions/data-residency.md#project-data-region), enable region restriction.

For new projects with agents hosted in the EU, region restriction is enabled by default. To enable it for an existing project, sign in to [LiveKit Cloud](https://cloud.livekit.io) and select **Project** → **Settings**. In the **Data and privacy** section, set **Inference region restriction** to **Enabled**.

When enabled, LiveKit Inference only routes requests to models with an endpoint in your project's data region. For a project with the EU data region, this limits inference to models served from the EU. Models without an endpoint in your data region are shown as unavailable in the [Agent Builder](https://docs.livekit.io/agents/start/builder.md).

> 🔥 **For agents deployed to LiveKit Cloud**
> 
> Region restriction is for requests from agents deployed to LiveKit Cloud. Don't rely on it for an agent that runs anywhere else, such as on your own machine during development or on your own servers. Those requests are restricted only if they reach a gateway that enforces the setting. To restrict them reliably, [set the region in your agent code](#restrict-in-code) instead.

Region restriction applies only to models routed through LiveKit Inference. Provider plugins send requests directly to the provider, so you must configure the provider's regional endpoint separately. To configure EU data residency across the rest of your stack, see [EU data residency](https://docs.livekit.io/deploy/admin/regions/data-residency.md).

### Restrict a model in code

Available in:
- [ ] Node.js
- [x] Python

> 🔥 **Not for agents deployed to LiveKit Cloud**
> 
> For agents deployed to LiveKit Cloud, use the [**Inference region restriction**](#region-restriction) project setting instead. Your code can't override that setting: where it's enforced, LiveKit Inference ignores `region_restrictions` on requests from those agents.
> 
> If the setting is off, or isn't enforced where the agent runs, `region_restrictions` still limits each model to endpoints in the region you set. However, requests go to the gateway that LiveKit Cloud configures for the agent, not the one in that region, and fail if that gateway doesn't offer the model in the region.

To restrict a model in an agent that runs outside LiveKit Cloud, set `region_restrictions` on its inference class. This requires `livekit-agents` 1.9.7 or later. The following example keeps every model in the EU:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/nova-3",
        language="en",
        region_restrictions="eu",
    ),
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
        region_restrictions="eu",
    ),
    tts=inference.TTS(
        model="cartesia/sonic-3",
        voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        region_restrictions="eu",
    ),
)

```

Each model takes one region: `"us"`, `"eu"`, or `"india"`. An empty or unsupported value raises a `ValueError`. The option is available on the STT, LLM, TTS, realtime, full-duplex, translation, and decision model classes in the `inference` module. It isn't available for avatars.

The option does two things:

- Limits the request, including any fallback models, to provider endpoints in the region. If the model has no endpoint there, the request fails instead of using another region.
- Sends the request to the LiveKit Inference gateway in the region, such as `https://eu.agent-gateway.livekit.cloud/v1`. If you pass `base_url` or set the `LIVEKIT_INFERENCE_URL` environment variable, that URL takes precedence.

Set the option on each model you want to restrict. Models without it aren't affected. Not every model is available in every region. For EU availability, see the **EU endpoint** column in the [model tables](#models).

## Data residency

Some models offer a dedicated endpoint in the EU, in addition to the global endpoint. A checkmark in the **EU endpoint** column of the model tables means the model has an EU endpoint, which lets you keep inference requests in the EU with [region restriction](#region-restriction).

## Low-priority requests

Tag background LLM workloads that can wait, such as evaluation suites, offline scoring, or load tests, as low priority so bursty traffic doesn't exhaust the quota for your project and affect live voice sessions. Keep live interactive calls at standard priority.

Set `inference_class="low"` in Python or `inferenceClass: "low"` in Node.js on the `inference.LLM` class, or pass it per request to the `chat()` method. The class defaults to `standard`.

**Python**:

```python
from livekit.agents import inference

# Apply low priority to every request from this LLM instance
eval_llm = inference.LLM(
    model="google/gemma-4-31b-it",
    inference_class="low",
)

# Or override it for a single request
stream = eval_llm.chat(chat_ctx=chat_ctx, inference_class="low")

```

---

**Node.js**:

```typescript
import { inference } from '@livekit/agents';

// Apply low priority to every request from this LLM instance
const evalLlm = new inference.LLM({
    model: "google/gemma-4-31b-it",
    inferenceClass: "low",
});

// Or override it for a single request
const stream = evalLlm.chat({ chatCtx, inferenceClass: "low" });

```

If you call the `/v1/chat/completions` endpoint directly, pass the `X-LiveKit-Inference-Priority: low` HTTP header. Omitted or unrecognized values default to `standard`.

Pacing applies only to Chat Completions requests at `/v1/chat/completions`. Low-priority requests behave as follows:

- **Shared quota and billing.** Low-priority requests count toward the same per-project requests-per-minute and tokens-per-minute [LLM rate limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md#llm-rate-limits) as interactive traffic, and bill at the same standard rates. Low-priority traffic has no separate quota.
- **Pacing over 75% utilization.** LiveKit Inference queues low-priority requests and releases them at a paced rate when your project uses more than 75% of its per-minute request or token limit. It also paces them when a 10-second burst of requests exceeds 75% of the prorated 10-second limit. This reserves 25% headroom for interactive traffic, with an absolute floor of 8 requests or tokens for small limits.
- **Queue limits and `429` responses.** Queued requests wait up to 60 seconds, or half the request timeout if that's shorter. If the wait expires or the per-project queue reaches 1,024 waiting requests, LiveKit Inference returns HTTP `429` with a `Retry-After` header of up to 30 seconds.
- **Reduced fallback hedging.** Low-priority requests don't trigger speculative fallback hedging by default. Latency can be higher or more variable during upstream slowdowns.
- **Automatic tagging in simulations and evaluations.** Text-mode [Agent Simulations](https://docs.livekit.io/testing/simulations.md#text-mode) send the `X-LiveKit-Inference-Priority: low` header on every LLM request, overriding the class configured on the model. Python evaluation judges that use the `inference.LLM` class always run at `low`. Audio simulations keep their configured priority so latency matches production.

## Models

The following tables list all models currently available through LiveKit Inference.

- **[Pricing](https://livekit.com/pricing/inference)**: See the latest pricing for all LiveKit Inference models.

### Large language models (LLM)

Browse the available large language models by model family.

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

### Speech-to-text (STT)

Browse the available speech-to-text models by model family.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| STT 3.7 Realtime Agent | `assemblyai/assemblyai-stt-3-7-realtime-agent` | `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT`, `tr`, `nl`, `sv`, `no`, `da`, `fi`, `hi`, `vi`, `ar`, `he`, `ja`, `ur`, `zh`, `ru`, `ko`, `ca`, `gl`, `ro`, `et`, `fa`, `yue`, `af`, `mr`, `zu`, `xh`, `nn` | ✓ |
| Universal-3.6 Pro | `assemblyai/universal-3-6-pro` | `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT`, `tr`, `nl`, `sv`, `no`, `da`, `fi`, `hi`, `vi`, `ar`, `he`, `ja`, `ur`, `zh`, `ru`, `ko`, `ca`, `gl`, `ro`, `et`, `fa`, `yue`, `af`, `mr`, `zu`, `xh`, `nn` | ✓ |
| Universal-3.5 Pro | `assemblyai/universal-3-5-pro` **DEPRECATED** (retires February 1, 2027; use `assemblyai/assemblyai-stt-3-7-realtime-agent`) | `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT`, `tr`, `nl`, `sv`, `no`, `da`, `fi`, `hi`, `vi`, `ar`, `he`, `ja`, `ur`, `zh` | ✓ |
| Universal-Streaming | `assemblyai/universal-streaming` **DEPRECATED** (retires February 1, 2027; use `assemblyai/assemblyai-stt-3-7-realtime-agent`) | `en`, `en-US` | ✓ |
| Universal-Streaming-Multilingual | `assemblyai/universal-streaming-multilingual` **DEPRECATED** (retires February 1, 2027; use `assemblyai/assemblyai-stt-3-7-realtime-agent`) | `multi`, `en`, `en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, `en-NZ`, `es`, `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-EC`, `es-GT`, `es-CU`, `es-BO`, `es-DO`, `es-HN`, `es-PY`, `es-SV`, `es-NI`, `es-CR`, `es-PA`, `es-UY`, `es-PR`, `fr`, `fr-FR`, `fr-CA`, `fr-BE`, `fr-CH`, `de`, `de-DE`, `de-AT`, `de-CH`, `it`, `it-IT`, `it-CH`, `pt`, `pt-BR`, `pt-PT` | ✓ |

#### [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Flux | `deepgram/flux-general-en` | `en` | ✓ |
| Flux (Multilingual) | `deepgram/flux-general-multi` | `multi`, `en`, `es`, `fr`, `de`, `hi`, `ru`, `pt`, `ja`, `it`, `nl` | ✓ |
| Nova-3 | `deepgram/nova-3` | `ar`, `ar-AE`, `ar-SA`, `ar-QA`, `ar-KW`, `ar-SY`, `ar-LB`, `ar-PS`, `ar-JO`, `ar-EG`, `ar-SD`, `ar-TD`, `ar-MA`, `ar-DZ`, `ar-TN`, `ar-IQ`, `ar-IR`, `be`, `bn`, `bs`, `bg`, `ca`, `hr`, `cs`, `da`, `da-DK`, `nl`, `nl-BE`, `en`, `en-US`, `en-AU`, `en-GB`, `en-IN`, `en-NZ`, `et`, `fi`, `fr`, `fr-CA`, `de`, `de-CH`, `el`, `he`, `hi`, `hu`, `id`, `it`, `ja`, `kn`, `ko`, `ko-KR`, `lv`, `lt`, `mk`, `ms`, `mr`, `no`, `fa`, `pl`, `pt`, `pt-BR`, `pt-PT`, `ro`, `ru`, `sr`, `sk`, `sl`, `es`, `es-419`, `sv`, `sv-SE`, `tl`, `ta`, `te`, `tr`, `uk`, `ur`, `vi`, `zh`, `zh-CN`, `zh-Hans`, `zh-TW`, `zh-Hant`, `zh-HK`, `multi` | ✓ |
| Nova-3 Medical | `deepgram/nova-3-medical` | `en`, `en-US`, `en-AU`, `en-CA`, `en-GB`, `en-IE`, `en-IN`, `en-NZ` | ✓ |
| Nova-3 Pharma | `deepgram/nova-3-pharma` | `en`, `en-US`, `en-AU`, `en-CA`, `en-GB`, `en-IE`, `en-IN`, `en-NZ` | ✓ |
| Nova-2 | `deepgram/nova-2` | `multi`, `bg`, `ca`, `zh`, `zh-CN`, `zh-Hans`, `zh-TW`, `zh-Hant`, `zh-HK`, `cs`, `da`, `da-DK`, `nl`, `nl-BE`, `en`, `en-US`, `en-AU`, `en-GB`, `en-NZ`, `en-IN`, `et`, `fi`, `fr`, `fr-CA`, `de`, `de-CH`, `el`, `hi`, `hu`, `id`, `it`, `ja`, `ko`, `ko-KR`, `lv`, `lt`, `ms`, `no`, `pl`, `pt`, `pt-BR`, `pt-PT`, `ro`, `ru`, `sk`, `es`, `es-419`, `sv`, `sv-SE`, `th`, `th-TH`, `tr`, `uk`, `vi` | ✓ |
| Nova-2 Conversational AI | `deepgram/nova-2-conversationalai` | `en`, `en-US` | ✓ |
| Nova-2 Medical | `deepgram/nova-2-medical` | `en`, `en-US` | ✓ |
| Nova-2 Phone Call | `deepgram/nova-2-phonecall` | `en`, `en-US` | ✓ |

#### [Cartesia](https://docs.livekit.io/agents/models/stt/cartesia.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Ink 2 | `cartesia/ink-2` | `en` | ✓ |
| Ink Whisper | `cartesia/ink-whisper` | `en`, `zh`, `de`, `es`, `ru`, `ko`, `fr`, `ja`, `pt`, `tr`, `pl`, `ca`, `nl`, `ar`, `sv`, `it`, `id`, `hi`, `fi`, `vi`, `he`, `uk`, `el`, `ms`, `cs`, `ro`, `da`, `hu`, `ta`, `no`, `th`, `ur`, `hr`, `bg`, `lt`, `la`, `mi`, `ml`, `cy`, `sk`, `te`, `fa`, `lv`, `bn`, `sr`, `az`, `sl`, `kn`, `et`, `mk`, `br`, `eu`, `is`, `hy`, `ne`, `mn`, `bs`, `kk`, `sq`, `sw`, `gl`, `mr`, `pa`, `si`, `km`, `sn`, `yo`, `so`, `af`, `oc`, `ka`, `be`, `tg`, `sd`, `gu`, `am`, `yi`, `lo`, `uz`, `fo`, `ht`, `ps`, `tk`, `nn`, `mt`, `sa`, `lb`, `my`, `bo`, `tl`, `mg`, `as`, `tt`, `haw`, `ln`, `ha`, `ba`, `jw`, `su`, `yue` |  |

#### [Fish Audio](https://docs.livekit.io/agents/models/stt/fishaudio.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Fish Audio Transcribe Stream 2 | `fishaudio/transcribe-stream-2` | `multi`, `ar`, `as`, `az`, `bn`, `bs`, `cs`, `da`, `de`, `el`, `en`, `es`, `fa`, `fr`, `gu`, `he`, `hi`, `hr`, `hy`, `id`, `it`, `ja`, `jv`, `kk`, `kn`, `ko`, `lv`, `ml`, `mr`, `ms`, `ne`, `nl`, `or`, `pa`, `pl`, `ps`, `pt`, `ro`, `ru`, `sk`, `sr`, `sw`, `ta`, `te`, `th`, `tl`, `tr`, `uk`, `ur`, `uz`, `vi`, `yue`, `zh` |  |

#### [Gemini](https://docs.livekit.io/agents/models/stt/gemini.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Gemini 3.5 Transcribe Live | `google/gemini-3.5-transcribe-live` | `en`, `es`, `fr`, `de`, `it`, `pt`, `nl`, `pl`, `tr`, `ru`, `ar`, `hi`, `ja`, `ko`, `zh`, `id`, `th`, `vi`, `sv`, `da`, `no`, `fi`, `cs`, `el`, `he`, `uk` | ✓ |
| Gemini Transcribe Live 1 | `google/gemini-transcribe-live-1` | `en`, `es`, `fr`, `de`, `it`, `pt`, `nl`, `pl`, `tr`, `ru`, `ar`, `hi`, `ja`, `ko`, `zh`, `id`, `th`, `vi`, `sv`, `da`, `no`, `fi`, `cs`, `el`, `he`, `uk` |  |

#### [Inworld](https://docs.livekit.io/agents/models/stt/inworld.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Inworld STT 1 | `inworld/inworld-stt-1` | `en`, `en-US` |  |

#### [Meta](https://docs.livekit.io/agents/models/stt/meta.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Muse Voice Transcribe 1.0 | `meta/muse-voice-transcribe-1.0` | `ar`, `bn`, `de`, `en`, `es`, `fr`, `he`, `hi`, `id`, `it`, `ja`, `kn`, `ko`, `mr`, `ms`, `nl`, `pl`, `pt`, `ta`, `te`, `th`, `tl`, `tr`, `vi`, `zh` |  |

#### [Microsoft AI](https://docs.livekit.io/agents/models/stt/microsoft-ai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| MAI-Transcribe-2 | `microsoft/mai-transcribe-2-streaming` | `multi`, `af`, `ar`, `az`, `bg`, `bs`, `ca`, `cs`, `da`, `de`, `el`, `en`, `es`, `et`, `fa`, `fi`, `fr`, `gl`, `he`, `hi`, `hu`, `hy`, `id`, `is`, `it`, `ja`, `kk`, `kn`, `ko`, `lt`, `lv`, `mk`, `mr`, `ms`, `ne`, `nl`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tr`, `uk`, `ur`, `vi`, `zh` |  |

#### [OpenAI](https://docs.livekit.io/agents/models/stt/openai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| GPT-Live Transcribe | `openai/gpt-live-transcribe` | `af`, `ar`, `az`, `be`, `bg`, `bs`, `ca`, `cs`, `cy`, `da`, `de`, `el`, `en`, `es`, `et`, `fa`, `fi`, `fr`, `gl`, `he`, `hi`, `hr`, `hu`, `hy`, `id`, `is`, `it`, `iw`, `ja`, `kk`, `kn`, `ko`, `lt`, `lv`, `mi`, `mk`, `mr`, `ms`, `ne`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sr`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `uk`, `ur`, `vi`, `zh`, `zh-cn`, `zh-tw`, `zh-hk`, `yue`, `cmn`, `fil`, `multi` | ✓ |

#### [Soniox](https://docs.livekit.io/agents/models/stt/soniox.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Soniox Real-Time STT v6 | `soniox/stt-rt-v6` | `multi`, `af`, `sq`, `ar`, `az`, `eu`, `be`, `bn`, `bs`, `bg`, `ca`, `zh`, `hr`, `cs`, `da`, `nl`, `en`, `et`, `fi`, `fr`, `gl`, `de`, `el`, `gu`, `he`, `hi`, `hu`, `is`, `id`, `it`, `ja`, `kn`, `kk`, `ko`, `lv`, `lt`, `mk`, `ms`, `ml`, `mr`, `no`, `fa`, `pl`, `pt`, `pa`, `ro`, `ru`, `sr`, `sk`, `sl`, `es`, `su`, `sw`, `sv`, `tl`, `ta`, `te`, `th`, `tr`, `uk`, `ur`, `uz`, `vi`, `cy` |  |

#### [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Speechmatics Linden-1 | `speechmatics/linden-1` | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Oak-1 | `speechmatics/oak-1` | `multi`, `ar`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cs`, `cy`, `da`, `de`, `el`, `en`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Enhanced | `speechmatics/enhanced` **RETIRED** (October 5, 2026; use `speechmatics/linden-1`) | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Standard | `speechmatics/standard` **RETIRED** (October 5, 2026; use `speechmatics/linden-1`) | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |

#### [SpaceXAI](https://docs.livekit.io/agents/models/stt/spacexai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Speech to Text | `xai/stt-1` | `en`, `ar`, `cs`, `da`, `nl`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `ms`, `fa`, `pl`, `pt`, `ro`, `ru`, `es`, `sv`, `th`, `tr`, `vi`, `fil`, `mk` | ✓ |
| Speech to Text 2 | `xai/stt-2` | `en`, `ar`, `cs`, `da`, `nl`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `ms`, `fa`, `pl`, `pt`, `ro`, `ru`, `es`, `sv`, `th`, `tr`, `vi`, `fil`, `mk` | ✓ |

> ⚠️ **Retired models**
> 
> Retired models are no longer accessible. If you're using a retired model, switch to a currently available model.

### Text-to-speech (TTS)

Browse the available text-to-speech models by model family.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [AssemblyAI](https://docs.livekit.io/agents/models/tts/assemblyai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| AssemblyAI TTS 1 | `assemblyai/assemblyai-tts-1` | `en`, `es`, `de`, `fr`, `it`, `pt` | ✓ |
| AssemblyAI TTS 1.1 | `assemblyai/assemblyai-tts-1-1` | `en`, `es`, `de`, `fr`, `it`, `pt`, `af`, `ar`, `ca`, `da`, `fi`, `he`, `hi`, `ja`, `ko`, `nl`, `no`, `ro`, `ru`, `sv`, `tr`, `ur`, `vi`, `yue`, `zh` | ✓ |

#### [Cartesia](https://docs.livekit.io/agents/models/tts/cartesia.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Sonic 3 | `cartesia/sonic-3` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3 (2026-01-12) | `cartesia/sonic-3-2026-01-12` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3 Latest | `cartesia/sonic-3-latest` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3.5 | `cartesia/sonic-3.5` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3.5 (2026-05-04) | `cartesia/sonic-3.5-2026-05-04` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3.6 | `cartesia/sonic-3.6` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| Sonic 3.6 (2026-08-27) | `cartesia/sonic-3.6-2026-08-27` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| Sonic Latest | `cartesia/sonic-latest` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic Preview | `cartesia/sonic-preview` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| Sonic | `cartesia/sonic` **RETIRED** (June 1, 2026; use `cartesia/sonic-3`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr` | ✓ |
| Sonic 2 | `cartesia/sonic-2` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `ko` | ✓ |
| Sonic 3 (2025-10-27) | `cartesia/sonic-3-2025-10-27` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic Turbo | `cartesia/sonic-turbo` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `hi`, `ko` | ✓ |

#### [Deepgram](https://docs.livekit.io/agents/models/tts/deepgram.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Aura-2 | `deepgram/aura-2` | `en`, `en-US`, `en-PH`, `en-GB`, `en-AU`, `es`, `es-CO`, `es-MX`, `es-ES`, `es-419`, `es-AR`, `nl`, `nl-NL`, `fr`, `fr-FR`, `de`, `de-DE`, `it`, `it-IT`, `ja`, `ja-JP` | ✓ |
| Flux TTS | `deepgram/flux-tts` | `en`, `en-US`, `en-GB`, `en-AU`, `en-IN` | ✓ |
| Aura-1 | `deepgram/aura` **RETIRED** (February 13, 2026; use `deepgram/aura-2`) | `en`, `en-US`, `en-IE`, `en-GB` |  |

#### [Fish Audio](https://docs.livekit.io/agents/models/tts/fishaudio.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Drama 3 | `fishaudio/drama-3` | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |
| S2 Pro | `fishaudio/s2-pro` | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |
| S2.1 Pro | `fishaudio/s2.1-pro` | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |
| S3 Pro | `fishaudio/s3-pro` | `en`, `ja`, `de`, `ko`, `es`, `ru`, `ar`, `fr`, `pt`, `hi`, `zh`, `bn`, `tr`, `id`, `vi`, `th`, `el`, `pl`, `nl`, `it`, `cs`, `az`, `sh`, `sq`, `he`, `fa` |  |
| S2.1 Pro Free | `fishaudio/s2.1-pro-free` **RETIRED** (September 25, 2026; use `fishaudio/s2.1-pro`) | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |

#### [Gemini](https://docs.livekit.io/agents/models/tts/gemini.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Gemini 3.8 Flash-Lite TTS | `google/gemini-3.8-flash-lite-tts` | `en`, `ace`, `af`, `ak`, `am`, `hy`, `as`, `awa`, `ban`, `bn`, `bjn`, `eu`, `be`, `bho`, `bs`, `bug`, `bg`, `yue`, `ca`, `ceb`, `ckb`, `hne`, `zh`, `hr`, `cs`, `da`, `nl`, `arz`, `et`, `fil`, `fr`, `gl`, `lg`, `ka`, `de`, `el`, `gu`, `ht`, `mn`, `ha`, `he`, `hi`, `hu`, `is`, `ilo`, `id`, `fa`, `it`, `ja`, `jv`, `kam`, `kn`, `ks`, `kk`, `km`, `ki`, `rw`, `kg`, `ko`, `ky`, `lo`, `ln`, `mk`, `mag`, `mai`, `ml`, `mt`, `mni`, `mr`, `min`, `lus`, `ne`, `fuv`, `az`, `nso`, `uz`, `nb`, `no`, `nn`, `ny`, `or`, `pl`, `pt`, `pa`, `ro`, `ru`, `sat`, `sr`, `si`, `sk`, `ps`, `es`, `ar`, `lv`, `ms`, `ta`, `te`, `vi` |  |
| Gemini 3.8 Flash TTS | `google/gemini-3.8-flash-tts` | `en`, `ace`, `af`, `ak`, `am`, `hy`, `as`, `awa`, `ban`, `bn`, `bjn`, `ba`, `eu`, `be`, `bem`, `bho`, `bs`, `bug`, `bg`, `my`, `yue`, `ca`, `ceb`, `ckb`, `hne`, `zh`, `crh`, `hr`, `cs`, `da`, `nl`, `dyu`, `dz`, `arz`, `et`, `fil`, `fi`, `fr`, `gl`, `lg`, `ka`, `de`, `el`, `gn`, `gu`, `ht`, `mn`, `ha`, `he`, `hi`, `hu`, `is`, `ig`, `ilo`, `id`, `fa`, `it`, `ja`, `jv`, `kab`, `kam`, `kn`, `ks`, `kk`, `km`, `ki`, `rw`, `kg`, `ko`, `ky`, `lo`, `ltg`, `ln`, `lt`, `lb`, `mk`, `mag`, `mai`, `ml`, `mt`, `mni`, `mr`, `min`, `lus`, `ne`, `fuv`, `az`, `nso`, `uz`, `nb`, `no`, `nn`, `ny`, `oc`, `or`, `pag`, `pl`, `pt`, `pa`, `ro`, `ru`, `sat`, `sr`, `sd`, `si`, `sk`, `sl`, `so`, `ps`, `st`, `es`, `ar`, `lv`, `ms`, `sw`, `ss`, `sv`, `tg`, `ta`, `te`, `th`, `ti`, `sq`, `ug`, `vi` |  |

#### [Gradium](https://docs.livekit.io/agents/models/tts/gradium.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Gradium TTS | `gradium/default` | `en`, `fr`, `de`, `es`, `pt`, `it`, `nl`, `sv`, `no`, `fi`, `pl`, `ar`, `hi`, `ja`, `ko` | ✓ |
| Gradium TTS Beta | `gradium/gradium-tts-beta` | `en`, `fr`, `de`, `es`, `pt` | ✓ |

#### [Inworld](https://docs.livekit.io/agents/models/tts/inworld.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Realtime TTS 2.0 | `inworld/inworld-tts-2` | `en`, `zh`, `ja`, `ko`, `ru`, `it`, `es`, `pt`, `fr`, `de`, `pl`, `nl`, `hi`, `he`, `ar`, `af`, `sq`, `am`, `hy`, `as`, `az`, `eu`, `be`, `bn`, `bg`, `my`, `yue`, `ca`, `ceb`, `hr`, `cs`, `da`, `yih`, `arz`, `et`, `fil`, `fi`, `gl`, `gbm`, `ka`, `el`, `gu`, `afb`, `ht`, `acw`, `hu`, `is`, `id`, `jv`, `kn`, `kk`, `kok`, `lo`, `lv`, `ayl`, `lt`, `lb`, `mk`, `mai`, `mg`, `ms`, `ml`, `mr`, `mn`, `ars`, `ne`, `uzn`, `nb`, `nn`, `or`, `acx`, `ps`, `fa`, `pms`, `pa`, `ro`, `sr`, `sd`, `si`, `sk`, `sl`, `sw`, `sv`, `ta`, `te`, `th`, `aeb`, `tr`, `uk`, `ur`, `uz`, `vi`, `vro`, `cy` | ✓ |
| Realtime TTS 2.0 Flash | `inworld/inworld-tts-2-flash` | `en`, `zh`, `ja`, `ko`, `ru`, `it`, `es`, `pt`, `fr`, `de`, `pl`, `nl`, `hi`, `he`, `ar`, `af`, `sq`, `am`, `hy`, `as`, `az`, `eu`, `be`, `bn`, `bg`, `my`, `yue`, `ca`, `ceb`, `hr`, `cs`, `da`, `yih`, `arz`, `et`, `fil`, `fi`, `gl`, `gbm`, `ka`, `el`, `gu`, `afb`, `ht`, `acw`, `hu`, `is`, `id`, `jv`, `kn`, `kk`, `kok`, `lo`, `lv`, `ayl`, `lt`, `lb`, `mk`, `mai`, `mg`, `ms`, `ml`, `mr`, `mn`, `ars`, `ne`, `uzn`, `nb`, `nn`, `or`, `acx`, `ps`, `fa`, `pms`, `pa`, `ro`, `sr`, `sd`, `si`, `sk`, `sl`, `sw`, `sv`, `ta`, `te`, `th`, `aeb`, `tr`, `uk`, `ur`, `uz`, `vi`, `vro`, `cy` |  |
| Realtime TTS | `inworld/inworld-tts-1` **RETIRED** (June 1, 2026; use `inworld/inworld-tts-2-flash`) | `en`, `es`, `fr`, `ko`, `nl`, `zh`, `de`, `it`, `ja`, `pl`, `pt`, `ru`, `hi`, `he`, `ar` |  |
| Realtime TTS Max | `inworld/inworld-tts-1-max` **RETIRED** (June 1, 2026; use `inworld/inworld-tts-2`) | `en`, `es`, `fr`, `ko`, `nl`, `zh`, `de`, `it`, `ja`, `pl`, `pt`, `ru`, `hi`, `he`, `ar` |  |

#### [Microsoft AI](https://docs.livekit.io/agents/models/tts/microsoft-ai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| MAI-Voice-2 | `microsoft/mai-voice-2` | `de`, `en`, `es`, `fr`, `hi`, `hu`, `it`, `ko`, `nl`, `pt`, `ro`, `ru`, `th`, `tr`, `zh` |  |

#### [Rime](https://docs.livekit.io/agents/models/tts/rime.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Coda | `rime/coda` | `en`, `es`, `fr`, `de`, `hi`, `ja`, `pt`, `ar` |  |
| Mist v3 | `rime/mistv3` | `en`, `es`, `fr`, `de`, `hi` |  |
| Arcana | `rime/arcana` **RETIRED** (August 19, 2026; use `rime/coda`) | `en`, `es`, `fr`, `de`, `hi`, `he`, `ja`, `pt`, `ar` |  |
| Mist | `rime/mist` **RETIRED** (October 1, 2026; use `rime/mistv3`) | `en` |  |
| Mist v2 | `rime/mistv2` **RETIRED** (October 1, 2026; use `rime/mistv3`) | `en`, `es`, `fr`, `de` |  |

#### [SpaceXAI](https://docs.livekit.io/agents/models/tts/spacexai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Text to Speech | `xai/tts-1` | `auto`, `en`, `ar-EG`, `ar-SA`, `ar-AE`, `bn`, `zh`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `pt-BR`, `pt-PT`, `ru`, `es-MX`, `es-ES`, `tr`, `vi` | ✓ |

> ⚠️ **Retired models**
> 
> Retired models are no longer accessible. If you're using a retired model, switch to a currently available model.

### Realtime models

Browse the available realtime models by provider. Realtime models, also called speech-to-speech models, consume and produce speech directly. They replace the cascaded STT-LLM-TTS pipeline. To learn more about how they differ, see the [realtime models overview](https://docs.livekit.io/agents/models/realtime.md). Each model is either [turn-based or full-duplex](https://docs.livekit.io/agents/models/realtime.md#realtime-model-types).

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [Fish Audio Realtime](https://docs.livekit.io/agents/models/realtime/fishaudio.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Realtime 1 Mini | `fishaudio/realtime-1-mini` | Turn-based |  |

#### [Gemini Live API](https://docs.livekit.io/agents/models/realtime/gemini.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Gemini 3.8 Live | `google/gemini-3.8-live` | Turn-based | ✓ |
| Gemini 3.8 Live Extended Thinking | `google/gemini-3.8-live-extended-thinking` | Turn-based |  |
| Gemini 4 Live | `google/gemini-4-live` | Turn-based |  |
| Gemini Live 1 | `google/gemini-live-1` | Turn-based |  |
| Gemini Live Duplex 1 | `google/gemini-live-duplex-1` | Full-duplex |  |

#### [Meta Muse Realtime Voice](https://docs.livekit.io/agents/models/realtime/meta.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Muse Realtime Voice 1.0 | `meta/muse-realtime-voice-1.0` | Turn-based |  |

#### [OpenAI GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| GPT-Live 1.1 | `openai/gpt-live-1.1` | Full-duplex |  |
| GPT-Live 1 | `openai/gpt-live-1` **DEPRECATED** (retires June 1, 2027; use `openai/gpt-live-1.1`) | Full-duplex | ✓ |

#### [OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| GPT Realtime 2.1 | `openai/gpt-realtime-2.1` | Turn-based | ✓ |
| GPT Realtime 2.1 mini | `openai/gpt-realtime-2.1-mini` | Turn-based | ✓ |

#### [Rime Prism](https://docs.livekit.io/agents/models/realtime/rime.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Prism | `rime/prism` | Turn-based |  |

#### [SpaceXAI Grok Voice Agent API](https://docs.livekit.io/agents/models/realtime/spacexai.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Grok Voice 3.0 | `xai/grok-voice-3.0` | Turn-based |  |

To use a realtime model, pass an instance of the `RealtimeModel` class from the `inference` module to the `llm` argument of the `AgentSession` constructor. For a full-duplex model, use the class from that model's page instead, such as `DuplexModel` for [GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md#inference) or `GeminiLiveDuplexModel` for [Gemini Live Duplex 1](https://docs.livekit.io/agents/models/realtime/gemini.md#gemini-live-duplex-1-inference). The model ID needs the provider prefix.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="openai/gpt-realtime-2.1"),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.RealtimeModel({ model: "openai/gpt-realtime-2.1" }),
});

```

### Turn detection and interruption

LiveKit Inference also provides the models that the Agents framework uses for turn-taking:

- The [multimodal turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md) predicts when the user has finished speaking.
- [Adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md) distinguishes true interruptions from backchanneling while the agent is speaking.

## Billing

LiveKit Inference billing is based on usage. Discounted rates are available on the Scale plan. Custom rates are available on the Enterprise plan. Billing for realtime models varies by model. LiveKit Inference bills some by input and output tokens, and others by the minute. For rates, see [Realtime models](https://livekit.com/pricing/inference#realtime) on the pricing page. The turn detection and interruption models are included at no extra cost for agents deployed to LiveKit Cloud. For self-hosted agents, usage beyond a monthly development allowance is billed per request on the Ship and Scale plans. On the Build plan, the session falls back to `v1-mini` and VAD-based interruption detection at the limit. For pricing information, see the [LiveKit Inference pricing page](https://livekit.com/pricing/inference). For more information on quotas, limits, and billing for LiveKit Inference, see the following topics.

- **[Quotas and limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md)**: Guide to quotas and limits for LiveKit Cloud plans.

- **[Billing](https://docs.livekit.io/deploy/admin/billing.md)**: Guide to LiveKit Cloud invoices and billing cycles.

---

#### Contributing

---

## Contributing plugins

## Overview

The LiveKit Agents plugin framework is extensible and community-driven. Your plugin can integrate with new providers or directly load models for local inference.

For contribution guidelines, see the [Python](https://github.com/livekit/agents/?tab=contributing-ov-file) and [Node.js](https://github.com/livekit/agents-js/?tab=contributing-ov-file) SDK repositories.

## Submission forms

If you're a provider building a plugin for your service, submit the [new plugin partner form](https://docs.livekit.io/agents/models/contributing/plugin-partner.md) so the LiveKit team can review and publish your plugin and its docs page. You can submit before your plugin PR is open.

If your plugin is already in LiveKit Agents and you have a new model, feature, or release coming up, submit the [new model launch form](https://docs.livekit.io/agents/models/contributing/model-launch.md) so the LiveKit team can plan plugin updates, support, and co-marketing.

---

#### LLM

---

## Large language models (LLM) overview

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
