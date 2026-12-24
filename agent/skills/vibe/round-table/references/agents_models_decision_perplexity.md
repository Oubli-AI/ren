LiveKit docs › Build Agents › Models › Decision models › Perplexity

---

# Perplexity decision model

> How to use Perplexity decision models with LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [Perplexity](https://www.perplexity.ai/) Decider as a [decision model](https://docs.livekit.io/agents/models/decision.md) for your agents. Decider answers all of your questions in one request. It can also search the web before it answers, with [web grounding](#web-grounding).

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[perplexity]~=1.9"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-perplexity@1.x

```

### Authentication

The Perplexity plugin requires a [Perplexity API key](https://console.perplexity.ai/project/keys).

Set `PERPLEXITY_API_KEY` in your `.env` file.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import perplexity

decision_model = perplexity.DecisionModel(model="pplx-decider-flash-latest")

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
import * as perplexity from '@livekit/agents-plugin-perplexity';

const decisionModel = new perplexity.DecisionModel({ model: 'pplx-decider-flash-latest' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/perplexity/index.html#livekit.plugins.perplexity.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_perplexity.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `pplx-decider-flash-latest`: The Decider model to use. For supported IDs, see [Models](#models).

- **`api_key`** _(str)_ (optional): Perplexity API key. Defaults to the `PERPLEXITY_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

- **`mode`** _(str)_ (optional): The search mode. If you don't set it, the model answers from the conversation only. To learn more, see [Web grounding](#web-grounding).

Valid values are: `"web_grounding"`.

### Models

The plugin uses `pplx-decider-flash-latest` by default. To use another model, set the `model` parameter:

| Model ID | Description |
| --- | --- |
| `pplx-decider-flash-latest` | The default. An alias that points to the newest version of the Flash model. Flash is the low-latency model, for questions that the agent waits for during a turn. |
| `pplx-decider-flash-v1.3` | A fixed version of the Flash model. |
| `pplx-decider-latest` | An alias that points to the newest version of the larger model. The larger model is more accurate, for questions that you ask [during a session](https://docs.livekit.io/agents/logic/decisions.md#background) without waiting for the answer. |
| `pplx-decider-v1.3` | A fixed version of the larger model. |
| `pplx-decider-v1.2` | An earlier fixed version of the larger model. |

Use a fixed version to keep results consistent. The `latest` aliases point to a new version each time Perplexity releases one.

## Web grounding

By default, the model answers from the conversation only. With web grounding, the model searches the web once for each question, and adds the search results to the input before it answers. Use web grounding when a question needs facts that the conversation doesn't contain, such as current information about a product, an event, or a public figure.

Each search adds latency, and Perplexity bills each search. Use web grounding for questions that you ask [during a session](https://docs.livekit.io/agents/logic/decisions.md#background) without waiting for the answer, not in a [guardrail](https://docs.livekit.io/agents/logic/decisions.md#guardrails), where the agent's reply waits for each search.

To turn on web grounding, set the `mode` parameter:

**Python**:

```python
from livekit.plugins import perplexity

decision_model = perplexity.DecisionModel(
    model="pplx-decider-latest",
    mode="web_grounding",
)

```

---

**Node.js**:

```typescript
import * as perplexity from '@livekit/agents-plugin-perplexity';

const decisionModel = new perplexity.DecisionModel({
  model: 'pplx-decider-latest',
  mode: 'web_grounding',
});

```

## Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

For choice and score questions, the answer can also have a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using Perplexity with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.438Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/perplexity.md](https://docs.livekit.io/agents/models/decision/perplexity.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).