LiveKit docs › Build Agents › Models › LLM › Meta

---

# Meta LLM

> How to use Meta Muse Spark and Muse Wonder with LiveKit Agents.

## Overview

Meta Muse Spark and Muse Wonder are available through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md). Use your LiveKit Cloud credentials without a separate Meta API key. Usage is billed through LiveKit Cloud. For current rates, see the [inference pricing page](https://livekit.com/pricing/inference#llm).

## LiveKit Inference

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Providers | EU endpoint |
| ---------- | -------- | -------- | ------ |
| Muse Ember 1.1 | `meta/muse-ember-1.1` | `meta` |  |
| Muse Spark 1.3 | `meta/muse-spark-1.3` | `meta` |  |
| Muse Wonder 1.0 | `meta/muse-wonder-1.0` | `meta` |  |

Meta recommends Muse Spark 1.3 for new work. Muse Wonder is a preview model. For model capabilities and preview limitations, see [Meta's model documentation](https://dev.meta.ai/docs/models).

If Muse Spark 1.3 is unavailable, LiveKit Inference retries the request on Muse Wonder 1.0. Retried requests are billed at Muse Wonder rates.

### Usage

Use the `LLM` class from the `inference` module in an `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="meta/muse-spark-1.3",
        extra_kwargs={
            "reasoning_effort": "minimal",
            "max_completion_tokens": 1024,
        },
    ),
    # ... stt, tts, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({
        model: "meta/muse-spark-1.3",
        modelOptions: {
            reasoning_effort: "minimal",
            max_completion_tokens: 1024,
        },
    }),
    // ... stt, tts, vad, turnHandling, etc.
});

```

To use Muse Wonder, set `model` to `meta/muse-wonder-1.0`.

### Parameters

The following are parameters for configuring Meta models with LiveKit Inference.

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`extra_kwargs`** _(dict)_ (optional): Additional Chat Completions parameters. In Node.js this parameter is called `modelOptions`.

#### Model parameters

Pass these fields inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Notes |
| --- | --- |
| `reasoning_effort` | Controls how much the model reasons before it responds. Use `minimal` to reduce reasoning latency. The `none` value isn't supported. In Node.js, TypeScript rejects `max` because the `modelOptions` type doesn't include it.

Valid values: `minimal`, `low`, `medium`, `high`, `xhigh`, and `max`. |
| `max_completion_tokens` | Limits the total output budget, including reasoning tokens. Reasoning tokens don't appear in the response, but they're billed as output tokens. |
| `tool_choice` | Controls how the model selects tools. Forced tool selection, `required`, and `none` aren't supported.

Valid values: `auto`. |

Meta supports streaming responses, function tools, and structured output through the Chat Completions API. The Responses API and hosted web search aren't available through this integration. Don't send `stop`, `logprobs`, or `top_logprobs`; LiveKit Inference rejects these parameters. To learn more, see Meta's [Chat Completions reference](https://dev.meta.ai/docs/protocols/chat-completions) and [reasoning guide](https://dev.meta.ai/docs/reasoning).

---

This document was rendered at 2026-12-24T14:31:38.285Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/llm/meta.md](https://docs.livekit.io/agents/models/llm/meta.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).