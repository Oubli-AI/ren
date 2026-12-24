LiveKit docs › Build Agents › Models › STT › Gemini

---

# Gemini STT

> How to use Gemini speech-to-text with LiveKit Agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?stt=google%2Fgemini-transcribe-live-1)**: Create a new agent in your browser using google/gemini-transcribe-live-1

## Overview

Gemini speech-to-text is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Google plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#stt).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access the Gemini Transcribe Live models without a separate Google API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Languages | EU endpoint |
| -------- | -------- | --------- | ------ |
| Gemini 3.5 Transcribe Live | `google/gemini-3.5-transcribe-live` | `en`, `es`, `fr`, `de`, `it`, `pt`, `nl`, `pl`, `tr`, `ru`, `ar`, `hi`, `ja`, `ko`, `zh`, `id`, `th`, `vi`, `sv`, `da`, `no`, `fi`, `cs`, `el`, `he`, `uk` | ✓ |
| Gemini Transcribe Live 1 | `google/gemini-transcribe-live-1` | `en`, `es`, `fr`, `de`, `it`, `pt`, `nl`, `pl`, `tr`, `ru`, `ar`, `hi`, `ja`, `ko`, `zh`, `id`, `th`, `vi`, `sv`, `da`, `no`, `fi`, `cs`, `el`, `he`, `uk` |  |

Both models return the transcript text and the recognized language. Neither returns word timestamps or speaker labels. For those, use the `gemini-transcribe-1` model through the [plugin](#plugin-usage).

### Usage

To use a Gemini transcription model, create an `STT` instance from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="google/gemini-transcribe-live-1",
        language="en"
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "google/gemini-transcribe-live-1",
        language: "en"
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

```

### Parameters

The `inference.STT` class accepts the following parameters:

- **`model`** _(string)_: The model to use for the STT. To learn which models are available, see [model IDs](#inference).

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) for the transcription. Leave it unset to let the model identify the language automatically. To learn more, see [Multilingual transcription](#multilingual).

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the model. For the supported fields, see [model parameters](#model-parameters). Unrecognized keys are rejected when the session starts.

In Node.js this parameter is called `modelOptions`.

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Type | Notes |
| --- | --- | --- |
| custom_vocabulary | `list[str]` | Phrases to bias recognition toward, such as product names, proper nouns, and jargon. Up to 1000 entries of up to 200 characters each. |
| language_codes | `list[str]` | BCP-47 codes that limit recognition. This is the multi-language form of `language` and takes precedence over it. Up to 32 entries. |
| mode | `"verbatim" | "smart"` | Transcript style for the `google/gemini-transcribe-live-1` model. Leave it unset to transcribe verbatim. To learn more, see [Transcription mode](#transcribe-models-mode). |

The following example pins recognition to English and Spanish and biases it toward two product names:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="google/gemini-transcribe-live-1",
        extra_kwargs={
            "language_codes": ["en-US", "es-ES"],
            "custom_vocabulary": ["LiveKit", "Agents Playground"],
        },
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

```

### Multilingual transcription

Both models detect the spoken language automatically and keep transcribing when the speaker switches languages mid-conversation. Leave both `language` and `language_codes` unset to use this behavior.

To limit detection to a known set of languages, pass `language_codes` in `extra_kwargs`. Each model still detects the language, but only from the set you give it.

Both models support `ar`, `cs`, `da`, `de`, `el`, `en`, `es`, `fi`, `fr`, `he`, `hi`, `id`, `it`, `ja`, `ko`, `nl`, `no`, `pl`, `pt`, `ru`, `sv`, `th`, `tr`, `uk`, `vi`, and `zh`.

### String descriptors

As a shortcut, you can also pass a [model ID](#inference) string directly to the `stt` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    stt="google/gemini-transcribe-live-1:en",
    # ... llm, tts, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "google/gemini-transcribe-live-1:en",
    // ... llm, tts, vad, turnHandling, etc.
});

```

## Plugin

LiveKit's plugin support for Google lets you use the Gemini Transcribe models with your own Google credentials through the `google.beta.GeminiSTT` class.

Available in (BETA):
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[google]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-google@1.x

```

### Authentication

Authenticate with one of the following methods:

- For the Gemini API, set the `GOOGLE_API_KEY` environment variable or the `api_key` parameter.
- For Vertex AI, set `GOOGLE_GENAI_USE_VERTEXAI=true` or the `vertexai` parameter. Set the project with `GOOGLE_CLOUD_PROJECT` or the `project` parameter. Credentials come from `GOOGLE_APPLICATION_CREDENTIALS`, the `credentials` parameter, or the `credentials_path` parameter.

When you leave `vertexai` unset and pass credentials, a project, or a location without an API key, the `GeminiSTT` class uses Vertex AI. For more information about mounting files as secrets when deploying to LiveKit Cloud, see [File-mounted secrets](https://docs.livekit.io/deploy/agents/secrets.md#file-mounted-secrets).

### Usage

Use Gemini STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

The live models stream, so they don't need a `StreamAdapter` wrapper:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import google

session = AgentSession(
    stt=google.beta.GeminiSTT(
        model="gemini-transcribe-live-1",
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new AgentSession({
  stt: new google.beta.GeminiSTT({
    model: 'gemini-transcribe-live-1',
  }),
  // ... llm, tts, etc.
});

```

The `gemini-transcribe-1` model doesn't stream. In an `AgentSession`, set a VAD so the session can wrap the STT in a [`StreamAdapter`](https://docs.livekit.io/agents/models/stt.md#vad-and-streamadapter):

**Python**:

```python
from livekit.agents import AgentSession, inference
from livekit.plugins import google

session = AgentSession(
    stt=google.beta.GeminiSTT(
        model="gemini-transcribe-1",
    ),
    vad=inference.VAD(model="silero"),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new AgentSession({
  stt: new google.beta.GeminiSTT({
    model: 'gemini-transcribe-1',
  }),
  vad: new inference.VAD({ model: 'silero' }),
  // ... llm, tts, etc.
});

```

To transcribe a recording outside a session, use the `gemini-transcribe-1` model and call `recognize()` with the audio. With diarization, a clip can be up to 15 minutes long. Otherwise, the 100 MB request limit caps a clip at about 39 minutes of 16 kHz audio. Longer clips raise a `ValueError` in Python or a `TypeError` in Node.js.

[Speaker diarization](https://docs.livekit.io/agents/models/stt/diarization.md) features, including the [`MultiSpeakerAdapter`](https://docs.livekit.io/agents/models/stt/diarization.md#multispeakeradapter) class, don't work with the `gemini-transcribe-1` model in an `AgentSession`. The `StreamAdapter` wrapper doesn't report diarization support. To get speaker labels, enable the `diarization` parameter and call `recognize()`.

### Transcription mode

The transcription mode controls the transcript style. Verbatim mode transcribes every word as spoken, including fillers and false starts. Smart mode removes fillers and false starts. Transcription mode applies to the `gemini-transcribe-live-1` and `gemini-transcribe-1` models. To choose a mode, set the `mode` parameter. With LiveKit Inference, set `mode` in the [model parameters](#model-parameters). If you leave it unset, the model transcribes verbatim.

With the `gemini-transcribe-live-1` model, smart mode also lets the user edit earlier text by voice, for example "Actually, change Paris to Rome." Each final transcript then contains only the words that the turn added or rewrote. The full text so far is in the `document` key of `alternatives[0].metadata` on the speech event. An edit that only deletes text produces a final transcript with empty text and the updated document. A Live session lasts up to 10 minutes, and the document resets each time the session reconnects.

An `AgentSession` uses only the text of each final transcript and skips empty ones. To work with the edited document, read the speech event metadata in a custom STT node, as shown in [Provider-specific metadata](https://docs.livekit.io/agents/models/stt.md#provider-metadata).

### Parameters

This section describes some of the available parameters. In Node.js, use the camelCase form of each name, such as `languageCodes`. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/google/beta/index.html#livekit.plugins.google.beta.STT) for a complete list of all available parameters.

- **`model`** _("gemini-3.5-transcribe-live" | "gemini-transcribe-1" | "gemini-transcribe-live-1" | string)_ (optional) - Default: `gemini-3.5-transcribe-live`: The transcription model to use. To learn more, see the [Gemini speech-to-text documentation](https://ai.google.dev/gemini-api/docs/speech-to-text).

- **`language`** _(LanguageCode | None)_ (optional) - Default: `en-US`: [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) of the audio. The default limits recognition to English. To let the model detect the language, set `language` to `None` in Python or `null` in Node.js, or pass an empty `language_codes` list.

- **`language_codes`** _(list[str])_ (optional): BCP-47 codes for the languages in the audio. Overrides `language` when set. To let the model detect the language, pass an empty list.

- **`custom_vocabulary`** _(list[str])_ (optional): Terms to bias recognition toward, such as names, acronyms, and jargon. Accepts up to 1000 terms.

- **`mode`** _("verbatim" | "smart")_ (optional): Transcript style for the `gemini-transcribe-live-1` and `gemini-transcribe-1` models. Leave it unset to transcribe verbatim. To learn more, see [Transcription mode](#transcribe-models-mode).

- **`word_timestamps`** _(bool)_ (optional) - Default: `False`: Whether to return start and end times for each word in `SpeechData.words`. Requires the `gemini-transcribe-1` model, and doesn't work with smart mode or the `custom_vocabulary` parameter.

- **`diarization`** _(bool)_ (optional) - Default: `False`: Whether to set the speaker ID field on each word in `SpeechData.words`. Requires the `gemini-transcribe-1` model, and doesn't work with smart mode or the `custom_vocabulary` parameter.

- **`vertexai`** _(bool)_ (optional): Whether to use Vertex AI instead of the Gemini API. Falls back to the `GOOGLE_GENAI_USE_VERTEXAI` environment variable.

- **`location`** _(string)_ (optional) - Default: `global`: Google Cloud region to use for Vertex AI, such as `"us-central1"`. When the constructor selects Vertex AI and you don't set `location`, the plugin uses `"global"`, or `"us"` for the `gemini-transcribe-1` model. When the `GOOGLE_GENAI_USE_VERTEXAI` environment variable selects Vertex AI instead, the Google GenAI client reads `GOOGLE_CLOUD_LOCATION`.

Unsupported combinations of the `model`, `mode`, `custom_vocabulary`, `word_timestamps`, and `diarization` parameters raise an exception when you create a `GeminiSTT` instance. Python raises a `ValueError`, and Node.js throws a `TypeError`.

## Additional resources

The following resources provide more information about using Gemini STT with LiveKit Agents.

- **[Gemini audio docs](https://ai.google.dev/gemini-api/docs/audio)**: Gemini Developer API docs for audio understanding.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Gemini STT.

- **[Google Cloud STT](https://docs.livekit.io/agents/models/stt/google.md)**: Use Chirp and the other Google Cloud STT models instead.

- **[Google ecosystem guide](https://docs.livekit.io/agents/integrations/google.md)**: Overview of the entire Google AI and LiveKit Agents integration.

---

This document was rendered at 2026-12-24T14:31:39.978Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/gemini.md](https://docs.livekit.io/agents/models/stt/gemini.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).