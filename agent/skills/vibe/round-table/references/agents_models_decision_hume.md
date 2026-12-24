LiveKit docs › Build Agents › Models › Decision models › Hume

---

# Hume decision model

> How to use Hume decision models with LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use the [Hume](https://www.hume.ai/) Audio Decisions API as a [decision model](https://docs.livekit.io/agents/models/decision.md) for your agents. The model listens to a recording instead of reading a transcript, so it can answer questions about how the conversation sounds, such as tone, frustration, or one speaker talking over another.

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[hume]~=1.9.1"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-hume@^1.12.1

```

### Authentication

The Hume plugin requires a Hume API key. Create one on the [API keys page](https://cloud.hume.ai/settings/organization/api-keys) of Hume Cloud.

Set `HUME_API_KEY` in your `.env` file.

### Usage

Create a `DecisionModel` object and call `evaluate()` with a recording and the questions to ask. Pass the recording in the `audio` argument, as one `AudioFrame` object or a list of them. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to send audio, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md#audio-input).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import hume

decision_model = hume.DecisionModel()

# frames: a list of rtc.AudioFrame objects with the audio of the call
response = await decision_model.evaluate(
    audio=frames,
    input="A support call between a voice AI agent and a caller.",
    decisions={
        "frustrated": llm.Probability("Does the caller sound frustrated?"),
        "naturalness": llm.Score(
            "How natural does the agent sound?",
            levels=["Not at all", "2", "3", "4", "Extremely"],
        ),
    },
)

```

---

**Node.js**:

```typescript
import { llm } from '@livekit/agents';
import * as hume from '@livekit/agents-plugin-hume';

const decisionModel = new hume.DecisionModel();

// frames: an array of AudioFrame objects with the audio of the call
const response = await decisionModel.evaluate({
  audio: frames,
  input: 'A support call between a voice AI agent and a caller.',
  decisions: {
    frustrated: new llm.Probability('Does the caller sound frustrated?'),
    naturalness: new llm.Score('How natural does the agent sound?', [
      'Not at all',
      '2',
      '3',
      '4',
      'Extremely',
    ]),
  },
});

```

In the example, `frames` holds the audio to evaluate. An `AudioFrame` object holds a block of raw audio samples, with its sample rate and number of channels. The plugin combines the frames into one recording before it sends them.

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/hume/index.html#livekit.plugins.hume.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_hume.DecisionModel.html) for a complete list of all available parameters.

- **`api_key`** _(str)_ (optional): Hume API key. Defaults to the `HUME_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

## Audio and context

Each request has the following requirements:

- The request must include audio.
- The recording must be from 1 second to 5 minutes long. Most questions get better answers with 5 seconds or more.
- The `input` argument is optional. If you include it, Hume uses it as a description of the recording, such as the setting and who the speakers are. The text can have up to 1,000 characters.

The plugin mixes the frames to mono and changes the sample rate to 16 kHz before it sends them.

If the recording is too short or too long, or the text is too long, `evaluate()` raises a `ValueError` exception (throws an `Error` object in Node.js) before it sends a request.

Hume also limits the questions in each request, and rejects a request that goes over these limits:

- Each request can have up to 20 questions.
- Each choice question can have from 2 to 20 options.
- Each score question can have from 2 to 10 levels.

For all of Hume's limits, see [Limits and errors](https://dev.hume.ai/audio-decisions/docs/limits-and-errors) in the Hume documentation.

## Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

Hume's values estimate the share of human raters who would give that answer. They don't show how certain the model is. For example, a value of 0.7 for the `frustrated` question means that about 70% of raters would say that the caller sounds frustrated. Set your thresholds from audio that you have labeled. To compare recordings, send the same questions in the same order for each recording.

For choice and score questions, the answer also has a `provider_data["confidence"]` value (`providerData.confidence` in Node.js). The value shows how much the raters would agree, not how certain the model is.

If the plugin can't read the answer to a question, it puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

The `request_id` field of the response (`requestId` in Node.js) holds the Hume run ID. To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using Hume with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

This document was rendered at 2026-12-24T14:31:37.309Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/decision/hume.md](https://docs.livekit.io/agents/models/decision/hume.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).