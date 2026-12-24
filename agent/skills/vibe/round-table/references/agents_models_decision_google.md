LiveKit docs › Build Agents › Models › Decision models › Google

---

# Google decision model

> How to use Google decision models with LiveKit Agents.

## Overview

Google Gemini decision models are available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Google plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#decision).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Google Gemini decision models without a separate Google API key.

| Model name | Model ID |
| ---------- | -------- |
| Gemini Decision 2 | `google/gemini-decision-2` |

### Usage

To use a decision model from LiveKit Inference, use the `DecisionModel` class from the `inference` module. Call `evaluate()` with the conversation and the questions to ask. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import inference, llm

decision_model = inference.DecisionModel("google/gemini-decision-2")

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

const decisionModel = new inference.DecisionModel({ model: 'google/gemini-decision-2' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
  },
});

```

## Plugin

The Google plugin connects directly to the [Gemini API](https://ai.google.dev/gemini-api/docs) with your own API key, or to [Vertex AI](#vertex-ai) with your Google Cloud credentials. Gemini answers all of your questions in one request.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[google]~=1.9"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-google@1.x

```

### Authentication

The Google plugin requires authentication based on your chosen service:

- For [Vertex AI](#vertex-ai), set the `GOOGLE_APPLICATION_CREDENTIALS` environment variable to the path of the service account key file, or use another Google Cloud authentication method. For more information about mounting files as secrets when deploying to LiveKit Cloud, see [File-mounted secrets](https://docs.livekit.io/deploy/agents/secrets.md#file-mounted-secrets).
- For the Gemini API, set the `GOOGLE_API_KEY` environment variable to your [Gemini API key](https://aistudio.google.com/apikey).

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import google

decision_model = google.DecisionModel(model="gemini-decision-2")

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
import * as google from '@livekit/agents-plugin-google';

const decisionModel = new google.DecisionModel({ model: 'gemini-decision-2' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Vertex AI

To use Gemini decision models through [Vertex AI](https://docs.cloud.google.com/gemini/platform/models/capabilities/decisions), create a Google Gen AI SDK client for Vertex AI and pass it as the `client` parameter. The client authenticates with your [Google Cloud credentials](#authentication) instead of a Gemini API key. To create the client in Node.js, add the `@google/genai` package to your project.

Decisions on Vertex AI are in preview and support only the `gemini-decision-2` model. Use the `global` location or the `us` or `eu` multi-region location. Vertex AI doesn't support decisions in single-region locations, such as `us-central1`.

**Python**:

```python
from google import genai
from livekit.plugins import google

client = genai.Client(vertexai=True, project="my-project", location="global")

decision_model = google.DecisionModel(model="gemini-decision-2", client=client)

```

---

**Node.js**:

```typescript
import { GoogleGenAI } from '@google/genai';
import * as google from '@livekit/agents-plugin-google';

const client = new GoogleGenAI({ vertexai: true, project: 'my-project', location: 'global' });

const decisionModel = new google.DecisionModel({ model: 'gemini-decision-2', client });

```

Call `evaluate()` the same way as in [Usage](#plugin-usage).

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/google/index.html#livekit.plugins.google.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_google.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `gemini-decision-2`: The Gemini decision model to use.

- **`api_key`** _(str)_ (optional): Gemini API key. Defaults to the `GOOGLE_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

- **`client`** _(genai.Client)_ (optional): A Google Gen AI SDK client to use instead of `api_key`, for example to set your own HTTP options or to use [Vertex AI](#vertex-ai).

### Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

Each answer also has a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

If Gemini blocks the input, `evaluate()` raises an `APIError` exception (throws an `APIError` error in Node.js) and doesn't retry the request.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using Google with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.285Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/google.md](https://docs.livekit.io/agents/models/decision/google.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).