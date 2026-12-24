LiveKit docs › Build Agents › Models › Decision models › OpenAI

---

# OpenAI decision model

> How to use OpenAI decision models with LiveKit Agents.

## Overview

OpenAI decision models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [OpenAI plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#decision).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access OpenAI decision models without a separate OpenAI API key.

| Model name | Model ID |
| ---------- | -------- |
| GPT-6 Luna (Decisions) | `openai/gpt-6-luna-decisions` |

### Usage

To use a decision model from LiveKit Inference, use the `DecisionModel` class from the `inference` module. Call `evaluate()` with the conversation and the questions to ask. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import inference, llm

decision_model = inference.DecisionModel("openai/gpt-6-luna-decisions")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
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
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
  },
});

```

## Plugin

The OpenAI plugin connects directly to OpenAI's Decisions API with your own API key. OpenAI answers all of your questions in one request.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[openai]~=1.9"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-openai@1.x

```

### Authentication

The OpenAI plugin requires an [OpenAI API key](https://platform.openai.com/api-keys).

Set `OPENAI_API_KEY` in your `.env` file.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import openai

decision_model = openai.DecisionModel(model="gpt-6-luna")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
        "frustration": llm.Score(
            "How frustrated is the caller?",
            levels=["Calm", "Annoyed", "Angry"],
        ),
    },
)

```

---

**Node.js**:

```typescript
import { llm } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const decisionModel = new openai.DecisionModel({ model: 'gpt-6-luna' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/openai/index.html#livekit.plugins.openai.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_openai.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `gpt-6-luna`: The OpenAI decision model to use. The plugin uses OpenAI's model name, `gpt-6-luna`. LiveKit Inference serves the same model as `openai/gpt-6-luna-decisions`.

- **`api_key`** _(str)_ (optional): OpenAI API key. Defaults to the `OPENAI_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

### Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

For choice and score questions, the answer also has a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using OpenAI with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.578Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/openai.md](https://docs.livekit.io/agents/models/decision/openai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).