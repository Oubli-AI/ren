LiveKit docs › Build Agents › Models › Decision models › VLM Run

---

# VLM Run decision model

> How to use VLM Run decision models with LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use models from the [VLM Run](https://vlm.run/) gateway as a [decision model](https://docs.livekit.io/agents/models/decision.md) for your agents. The gateway answers all of your questions in one request.

VLM Run also provides an [LLM](https://docs.livekit.io/agents/models/llm/vlmrun.md).

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[vlmrun]~=1.9"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-vlmrun@1.x

```

### Authentication

The VLM Run plugin requires a [VLM Run API key](https://app.vlm.run).

Set `VLMRUN_API_KEY` in your `.env` file.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import vlmrun

decision_model = vlmrun.DecisionModel(model="qwen/qwen3.8-27b")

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
import * as vlmrun from '@livekit/agents-plugin-vlmrun';

const decisionModel = new vlmrun.DecisionModel({ model: 'qwen/qwen3.8-27b' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/vlmrun/index.html#livekit.plugins.vlmrun.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_vlmrun.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `qwen/qwen3.8-27b`: The gateway model to use. For supported IDs, see [Models](#models).

- **`api_key`** _(str)_ (optional): VLM Run API key. Defaults to the `VLMRUN_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

- **`base_url`** _(str)_ (optional): The root URL of the gateway. Defaults to the `VLMRUN_GATEWAY_BASE_URL` environment variable, then the `VLMRUN_GATEWAY_URL` environment variable, then `https://gateway.vlm.run`.

In Node.js this parameter is called `baseURL`.

### Models

The plugin uses `qwen/qwen3.8-27b` by default. To use another model, set the `model` parameter. The plugin includes the following model IDs:

| Model ID | Description |
| --- | --- |
| `qwen/qwen3.8-27b` | The default. Qwen 3.8, 27B parameters. |
| `qwen/qwen3.5-0.8b` | Qwen 3.5, 0.8B parameters. |
| `google/gemma-4-26b-a4b-it` | Gemma 4, 26B parameters. |
| `google/diffusiongemma-26b-a4b-it` | DiffusionGemma, 26B parameters. |

## Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

For choice and score questions, the answer can also have a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using VLM Run with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.509Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/vlmrun.md](https://docs.livekit.io/agents/models/decision/vlmrun.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).