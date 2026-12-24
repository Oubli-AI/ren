LiveKit docs › Build Agents › Models › Decision models › Overview

---

# Decision models overview

> Models and plugins that answer questions about the conversation, so that your agent can act on the answers.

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

---

This document was rendered at 2026-12-24T14:31:37.290Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision.md](https://docs.livekit.io/agents/models/decision.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).