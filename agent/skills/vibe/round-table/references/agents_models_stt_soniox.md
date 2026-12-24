LiveKit docs › Build Agents › Models › STT › Soniox

---

# Soniox STT

> Use Soniox speech-to-text with LiveKit Inference or the Soniox plugin for LiveKit Agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?stt=soniox%2Fstt-rt-v6)**: Create a new agent in your browser using soniox/stt-rt-v6

## Overview

Use [LiveKit Inference](#inference) to transcribe speech with Soniox without a separate Soniox API key. LiveKit Cloud manages usage, billing, and rate limits. To use your own Soniox account or translate speech in realtime, use the [Soniox plugin](#plugin).

## LiveKit Inference

`soniox/stt-rt-v6` is the default Soniox model on [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md). LiveKit bills for the time the transcription stream stays open, including silence. See [STT pricing](https://livekit.com/pricing/inference#stt).

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Languages | EU endpoint |
| -------- | -------- | --------- | ------ |
| Soniox Real-Time STT v6 | `soniox/stt-rt-v6` | `multi`, `af`, `sq`, `ar`, `az`, `eu`, `be`, `bn`, `bs`, `bg`, `ca`, `zh`, `hr`, `cs`, `da`, `nl`, `en`, `et`, `fi`, `fr`, `gl`, `de`, `el`, `gu`, `he`, `hi`, `hu`, `is`, `id`, `it`, `ja`, `kn`, `kk`, `ko`, `lv`, `lt`, `mk`, `ms`, `ml`, `mr`, `no`, `fa`, `pl`, `pt`, `pa`, `ro`, `ru`, `sr`, `sk`, `sl`, `es`, `su`, `sw`, `sv`, `tl`, `ta`, `te`, `th`, `tr`, `uk`, `ur`, `uz`, `vi`, `cy` |  |

### Usage

For automatic language detection, pass `"soniox/stt-rt-v6:multi"` as the `stt` argument to `AgentSession`. To provide additional context, use `inference.STT`. This example helps Soniox recognize two product names.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="soniox/stt-rt-v6",
        language="multi",
        extra_kwargs={"context": {"terms": ["LiveKit", "Soniox"]}},
    ),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: 'soniox/stt-rt-v6',
        language: 'multi',
        modelOptions: { context: { terms: ['LiveKit', 'Soniox'] } },
    }),
});

```

### Parameters

- **`model`** _(string)_: Use `soniox/stt-rt-v6` to select v6. Use `soniox` or `soniox/stt-rt` to follow the Soniox default.

- **`language`** _(LanguageCode)_ (optional): Set a [language code](https://docs.livekit.io/agents/models/stt.md#language-codes) such as `en` to give Soniox a hint. Omit the language or set it to `multi` to let Soniox detect the language without a hint. Final transcripts include the detected language.

- **`extra_kwargs`** _(dict)_ (optional): Pass the following options in `extra_kwargs` in Python or `modelOptions` in Node.js. Both SDKs use the field names shown here. Unsupported options, including `translation`, cause the session to fail.

| Option | Type | Description |
| --- | --- | --- |
| language_hints | `string[]` | [Expected languages](https://docs.soniox.com/stt/concepts/language-hints), such as `["en", "es"]`. A nonempty list overrides the hint from `language`. |
| language_hints_strict | `boolean` | Restrict recognition to the languages in `language_hints`. |
| enable_language_identification | `boolean` | Report the detected language. Defaults to `true`. |
| context | `string` or `object` | Provide domain vocabulary as text or as a [structured context object](https://docs.soniox.com/stt/concepts/context). |
| enable_speaker_diarization | `boolean` | Add [speaker labels](#inference-diarization) to transcripts. Defaults to `false`. |
| enable_endpoint_detection | `boolean` | Finalize speech segments automatically. Defaults to `true`. If you disable this option, the stream needs a `session.finalize` message to produce a final transcript. |
| max_endpoint_delay_ms | `integer` | Maximum wait after speech ends, from `500` to `3000` milliseconds. |
| endpoint_sensitivity | `float` | How readily Soniox ends a segment, from `-1` to `1`. Higher values finalize sooner. |
| endpoint_latency_adjustment_level | `integer` | Reduce endpoint latency on a scale from `0` to `3`. Higher values can reduce accuracy. |
| client_reference_id | `string` | A reference for the request, up to 256 characters. Defaults to the LiveKit Inference session ID. |

### Speaker labels

Set `enable_speaker_diarization` to `true` to label each transcript segment with a speaker. Read the label from `speaker_id` in Python or `speakerId` in Node.js. See [speaker diarization](https://docs.livekit.io/agents/models/stt/diarization.md) for details.

## Plugin

The [Soniox](https://soniox.com/) plugin connects directly to Soniox with your API key and supports [realtime translation](#realtime-translation).

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[soniox]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-soniox@1.x

```

### Authentication

The Soniox plugin requires an API key from the [Soniox console](https://console.soniox.com/).

Set `SONIOX_API_KEY` in your `.env` file.

### Usage

Use Soniox STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

Configure Soniox STT options when you create the `STT` instance:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import soniox

session = AgentSession(
   stt=soniox.STT(
      params=soniox.STTOptions(
         model="stt-rt-v6",
         language_hints=["en"]
      )
   ),
# ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   stt: new soniox.STT({
      model: 'stt-rt-v6',
      languageHints: ['en'],
   }),
   // ... llm, tts, etc.
});

```

### Speaker diarization

You can enable [speaker diarization](https://soniox.com/docs/stt/concepts/speaker-diarization) so the STT assigns a speaker identifier to each word or segment. When enabled, each token includes a `speaker` field and the STT reports `capabilities.diarization=True`.

The following example enables speaker diarization:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import soniox

session = AgentSession(
   stt=soniox.STT(
      params=soniox.STTOptions(
         model="stt-rt-v6",
         language_hints=["en"],
         enable_speaker_diarization=True,
      )
   ),
# ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   stt: new soniox.STT({
      model: 'stt-rt-v6',
      languageHints: ['en'],
      enableSpeakerDiarization: true,
   }),
   // ... llm, tts, etc.
});

```

You can use `MultiSpeakerAdapter` to detect the primary speaker and format the transcripts by speaker. To learn more, see [Primary speaker detection](https://docs.livekit.io/agents/models/stt/diarization.md#multispeakeradapter).

### Realtime translation

To use [realtime translation](https://soniox.com/docs/stt/rt/real-time-translation), pass a `TranslationConfig` to `STTOptions`. Soniox supports two translation modes: one-way and two-way.

#### One-way translation

To translate from any detected language into a single target language, set `type` to `"one_way"` and specify the target language. For example, to translate any spoken language into English:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import soniox

session = AgentSession(
   stt=soniox.STT(
      params=soniox.STTOptions(
         model="stt-rt-v6",
         translation=soniox.TranslationConfig(
            type="one_way",
            target_language="en",
         ),
      )
   ),
   # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   stt: new soniox.STT({
      model: 'stt-rt-v6',
      translation: {
         type: 'one_way',
         targetLanguage: 'en',
      },
   }),
   // ... llm, tts, etc.
});

```

#### Two-way translation

To translate back and forth between two languages, set `type` to `"two_way"` and specify the two languages. For example, to translate between English and Spanish:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import soniox

session = AgentSession(
   stt=soniox.STT(
      params=soniox.STTOptions(
         model="stt-rt-v6",
         translation=soniox.TranslationConfig(
            type="two_way",
            language_a="en",
            language_b="es",
         ),
      )
   ),
   # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   stt: new soniox.STT({
      model: 'stt-rt-v6',
      translation: {
         type: 'two_way',
         languageA: 'en',
         languageB: 'es',
      },
   }),
   // ... llm, tts, etc.
});

```

When translation is active, the first `SpeechData` in the `alternatives` list of each `SpeechEvent` (`alternatives[0]`) contains the translated text in the `text` field, and `language` holds the dominant target language.

#### Per-language segments

`SpeechData` splits the transcript by language. `source_languages` lists the language of each spoken segment and `source_texts` holds the matching text. In translation mode, `target_languages` and `target_texts` do the same for the translated output. In Node.js, the fields are `sourceLanguages`, `sourceTexts`, `targetLanguages`, and `targetTexts`.

For example, two-way English and Spanish translation of the spoken phrase `"No hablo español, but I speak English."` produces:

```python
text = "I don't speak Spanish, pero hablo inglés."
source_languages = ["es", "en"]
source_texts = ["No hablo español, ", "but I speak English."]
target_languages = ["en", "es"]
target_texts = ["I don't speak Spanish, ", "pero hablo inglés."]

```

Outside translation mode, `source_languages` and `source_texts` identify the language of each segment in code-switched audio.

### Endpoint detection

Soniox uses [endpoint detection](https://soniox.com/docs/stt/rt/endpoint-detection) to detect when a speech segment has ended and finalize its transcript. It identifies an endpoint as speech followed by enough silence. Finalizing sooner reduces latency, while waiting longer gives the model more context for accuracy. Three options let you tune this tradeoff:

- `max_endpoint_delay_ms` sets the maximum time Soniox waits after speech stops before it finalizes a segment.
- `endpoint_sensitivity` adjusts how readily the model commits an endpoint, where higher values finalize sooner.
- `endpoint_latency_adjustment_level` trades accuracy for lower endpoint latency, where higher values reduce latency.

Soniox supports `endpoint_sensitivity` and `endpoint_latency_adjustment_level` on v5 and v6. In Node.js, `endpointSensitivity` requires version 1.11.0 or later of the plugin.

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import soniox

session = AgentSession(
   stt=soniox.STT(
      params=soniox.STTOptions(
         model="stt-rt-v6",
         max_endpoint_delay_ms=2000,
         endpoint_sensitivity=0.5,
         endpoint_latency_adjustment_level=2,
      )
   ),
# ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   stt: new soniox.STT({
      model: 'stt-rt-v6',
      maxEndpointDelayMs: 2000,
      endpointSensitivity: 0.5,
      endpointLatencyAdjustmentLevel: 2,
   }),
   // ... llm, tts, etc.
});

```

### Parameters

This section describes some of the available options. See the [STTOptions reference](https://docs.livekit.io/reference/python/livekit/plugins/soniox/index.html#livekit.plugins.soniox.STTOptions) for a complete list.

In Python, pass these as an `STTOptions` object via the `params` argument. In Node.js, pass them directly to the `STT` constructor using their camelCase names (for example, `languageHints`, `enableSpeakerDiarization`).

- **`model`** _(string)_ (optional): The Soniox STT model to use. The Python plugin defaults to `stt-rt-v6` and the Node.js plugin defaults to `stt-rt-v4`. Set `model` to `stt-rt-v6` to select v6 explicitly in either SDK. See [Soniox models](https://docs.soniox.com/stt/models).

- **`context`** _(ContextObject | string)_ (optional) - Default: `None`: Free-form text, or a structured `ContextObject`, that provides additional context or vocabulary to bias transcription towards domain-specific terms.

- **`enable_language_identification`** _(boolean)_ (optional) - Default: `true`: When `true`, Soniox attempts to identify the language of the input audio.

- **`enable_speaker_diarization`** _(boolean)_ (optional) - Default: `false`: Set to `True` to enable [speaker diarization](#speaker-diarization).

- **`max_endpoint_delay_ms`** _(int)_ (optional): Maximum delay in milliseconds between when speech stops and Soniox finalizes an endpoint. Range: `500` to `3000`. Defaults to `2000` in Python and `500` in Node.js. See [endpoint detection](#endpoint-detection).

- **`endpoint_sensitivity`** _(float)_ (optional) - Default: `None`: How readily the model commits an endpoint, from `-1.0` to `1.0`. Higher values finalize sooner. Leave unset to use the Soniox default. See [endpoint detection](#endpoint-detection).

- **`endpoint_latency_adjustment_level`** _(int)_ (optional) - Default: `None`: How aggressively the model reduces endpoint latency, from `0` to `3`. Higher values reduce latency but can emit more endpoints and slightly reduce accuracy. Leave unset to use the Soniox default. See [endpoint detection](#endpoint-detection).

- **`translation`** _(TranslationConfig)_ (optional) - Default: `None`: Enable realtime translation. See [realtime translation](#realtime-translation) for details and examples.

## Additional resources

The following resources provide more information about using Soniox with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-soniox/)**: The `livekit-plugins-soniox` package on PyPI.

- **[Node.js package](https://www.npmjs.com/package/@livekit/agents-plugin-soniox)**: The `@livekit/agents-plugin-soniox` package on npm.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/soniox/index.html)**: Reference for the Soniox STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-soniox)**: View the source or contribute to the LiveKit Soniox STT plugin.

- **[Soniox docs](https://soniox.com/docs)**: Soniox's full docs site.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Soniox.

---

This document was rendered at 2026-12-24T14:31:40.691Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/soniox.md](https://docs.livekit.io/agents/models/stt/soniox.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).