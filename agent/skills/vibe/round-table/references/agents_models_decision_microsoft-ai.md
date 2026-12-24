LiveKit docs › Build Agents › Models › Decision models › Microsoft AI

---

# Microsoft AI decision model

> How to use Microsoft AI decision models with LiveKit Agents.

## Overview

Microsoft AI decision models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Microsoft AI plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to use your own Microsoft Foundry deployment and manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#decision).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Microsoft AI decision models without a separate Microsoft Foundry deployment.

| Model name | Model ID |
| ---------- | -------- |
| Microsoft Decision 1.1 | `microsoft/decision-1` |

### Usage

To use a decision model from LiveKit Inference, use the `DecisionModel` class from the `inference` module. Call `evaluate()` with the conversation and the questions to ask. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import inference, llm

decision_model = inference.DecisionModel("microsoft/decision-1")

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

const decisionModel = new inference.DecisionModel({ model: 'microsoft/decision-1' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
  },
});

```

## Plugin

The Microsoft AI plugin connects to [Microsoft-Decision-1](https://ai.azure.com/catalog/models/Microsoft-Decision-1) with your own credentials. The model answers all of your questions in one request. You deploy the model in Microsoft Foundry, and the plugin sends requests to the decision endpoint of your Foundry resource.

In Node.js, the Microsoft AI decision model is in the Azure plugin.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[microsoft-ai]~=1.9"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-azure@1.x

```

### Authentication

The plugin requires the decision endpoint URL of your Foundry resource, the deployment name of the model, and a Foundry resource key. Set them in your `.env` file, or pass them in the `url`, `model`, and `api_key` parameters:

```shell
MICROSOFT_AI_DECISION_URL=https://<your-resource>.services.ai.azure.com/providers/microsoft/v1/systemone
MICROSOFT_AI_DECISION_MODEL=<your-deployment-name>
MICROSOFT_AI_DECISION_API_KEY=<your-resource-key>

```

The URL is the endpoint of your Foundry resource, followed by `/providers/microsoft/v1/systemone`. The model is the name of your Microsoft-Decision-1 deployment in Foundry.

To use a Microsoft Entra ID token instead of a resource key, set the token as the API key, and set the [`auth_header`](#parameters) parameter to `Authorization`.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import microsoft_ai

decision_model = microsoft_ai.DecisionModel()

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
import * as azure from '@livekit/agents-plugin-azure';

const decisionModel = new azure.DecisionModel();

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/microsoft_ai/index.html#livekit.plugins.microsoft_ai.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_azure.DecisionModel.html) for a complete list of all available parameters.

- **`url`** _(str)_ (optional): Full URL of the decision endpoint of your Foundry resource. Defaults to the `MICROSOFT_AI_DECISION_URL` environment variable. The URL must use HTTPS. Only a local address, such as `localhost`, can use HTTP.

- **`model`** _(str)_ (optional): Foundry deployment name of the Microsoft-Decision-1 model. Defaults to the `MICROSOFT_AI_DECISION_MODEL` environment variable.

- **`api_key`** _(str)_ (optional): Foundry resource key, or a Microsoft Entra ID token. Defaults to the `MICROSOFT_AI_DECISION_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

- **`auth_header`** _(Literal['api-key', 'Authorization'])_ (optional) - Default: `api-key`: Header that carries the API key. Use `api-key` for a Foundry resource key. Use `Authorization` for a Microsoft Entra ID token, which the plugin sends as `Bearer <token>`. You can also set the `MICROSOFT_AI_DECISION_AUTH_HEADER` environment variable.

In Node.js this parameter is called `authHeader`.

Valid values are: `"api-key"`, `"Authorization"`.

### Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

For choice and score questions, the answer can also have a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using Microsoft AI with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.351Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/microsoft-ai.md](https://docs.livekit.io/agents/models/decision/microsoft-ai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).