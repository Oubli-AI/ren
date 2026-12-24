LiveKit docs › Build Agents › Models › Decision models › Zoom AI

---

# Zoom AI decision model

> How to use Zoom AI decision models with LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [Zoom Decisions](https://developers.zoom.us/docs/ai-services/decisions/) as a [decision model](https://docs.livekit.io/agents/models/decision.md) for your agents. Zoom Decisions answers all of your questions in one request.

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[zoom-ai]~=1.9.1"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-zoom@1.x

```

### Authentication

The Zoom AI plugin requires a Zoom AI Services API key with permission to use Decisions. To create a key, see [Get credentials](https://developers.zoom.us/docs/ai-services/auth/) in the Zoom documentation.

Set `ZOOM_AI_API_KEY` in your `.env` file.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import zoom_ai

decision_model = zoom_ai.DecisionModel(model="zoom-decisions")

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
import * as zoom from '@livekit/agents-plugin-zoom';

const decisionModel = new zoom.DecisionModel({ model: 'zoom-decisions' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/index.html#livekit.plugins.zoom_ai.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_zoom.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `zoom-decisions`: The Zoom Decisions model to use. For supported IDs, see [Models](#models).

- **`api_key`** _(str)_ (optional): Zoom AI Services API key. Defaults to the `ZOOM_AI_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

### Models

The plugin uses `zoom-decisions` by default. To use another model, set the `model` parameter:

| Model ID | Description |
| --- | --- |
| `zoom-decisions` | The default. Optimized for latency and cost. |
| `zoom-decisions-pro` | Optimized for accuracy and complex questions. |

The plugin doesn't support the `zoom-guardrails` model, because that model doesn't accept questions.

## Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

For choice and score questions, the answer can also have a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using Zoom AI with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.585Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/zoom-ai.md](https://docs.livekit.io/agents/models/decision/zoom-ai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).