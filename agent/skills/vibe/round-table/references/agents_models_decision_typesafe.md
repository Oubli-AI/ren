LiveKit docs › Build Agents › Models › Decision models › TypeSafe

---

# TypeSafe decision model

> How to use TypeSafe decision models with LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [TypeSafe](https://typesafe.ai) Jev as a [decision model](https://docs.livekit.io/agents/models/decision.md) for your agents. Jev answers all of your questions in one request. You can use Jev through the TypeSafe API or [OpenRouter](#openrouter).

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[typesafe]~=1.9"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-typesafe@1.x

```

### Authentication

The TypeSafe plugin requires a TypeSafe API key.

Set `TYPESAFE_API_KEY` in your `.env` file. To use Jev through OpenRouter, set `OPENROUTER_API_KEY` instead.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import typesafe

decision_model = typesafe.DecisionModel(model="jev-1.13.0")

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
import * as typesafe from '@livekit/agents-plugin-typesafe';

const decisionModel = new typesafe.DecisionModel({ model: 'jev-1.13.0' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/typesafe/index.html#livekit.plugins.typesafe.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_typesafe.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `jev-1.13.0`: The Jev model to use. For supported IDs, see [Models](#models).

- **`api_key`** _(str)_ (optional): TypeSafe API key. Defaults to the `TYPESAFE_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

### Models

The plugin uses `jev-1.13.0` by default. To use another version, set the `model` parameter:

| Model ID | Description |
| --- | --- |
| `jev-1.14.0` | The newest fixed version. |
| `jev-1.13.0` | The default. OpenRouter serves this version as `typesafe/jev-1.13`. |
| `jev-latest` | Moves to each new stable release. |
| `jev-preview` | Moves to each new release, including releases that aren't stable yet. |

Use a fixed version to keep results consistent, because the `jev-latest` and `jev-preview` aliases change as TypeSafe ships new versions.

## OpenRouter

You can also use Jev through OpenRouter's Decisions API. Set `OPENROUTER_API_KEY` in your `.env` file, and create the model with the `with_openrouter()` method (`withOpenRouter()` in Node.js):

**Python**:

```python
from livekit.plugins import typesafe

decision_model = typesafe.DecisionModel.with_openrouter()

```

---

**Node.js**:

```typescript
import * as typesafe from '@livekit/agents-plugin-typesafe';

const decisionModel = typesafe.DecisionModel.withOpenRouter();

```

The method accepts the following parameters:

- **`model`** _(str)_ (optional) - Default: `typesafe/jev-1.13`: The OpenRouter model ID.

- **`api_key`** _(str)_ (optional): OpenRouter API key. Defaults to the `OPENROUTER_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

## Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer. Jev rounds probabilities and scores to two decimal places.

For choice and score questions, the answer can also have a `provider_data["confidence"]` value (`providerData.confidence` in Node.js). The confidence value shows how concentrated the probability distribution is. A high confidence value doesn't mean that the answer is correct.

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using TypeSafe with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.456Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/typesafe.md](https://docs.livekit.io/agents/models/decision/typesafe.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).