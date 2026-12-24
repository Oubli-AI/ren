LiveKit docs › Build Agents › Models › TTS › AssemblyAI

---

# AssemblyAI TTS

> How to use AssemblyAI TTS with LiveKit Agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?tts=assemblyai%2Fassemblyai-tts-1-1)**: Create a new agent in your browser using assemblyai/assemblyai-tts-1-1

## Overview

AssemblyAI text-to-speech is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [AssemblyAI plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits, or to use voices cloned in your AssemblyAI account. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#tts).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access AssemblyAI TTS without a separate AssemblyAI API key.

| Model name | Model ID | Languages |
| --- | --- | --- |
| AssemblyAI TTS 1.1 | `assemblyai/assemblyai-tts-1-1` | `en`, `es`, `de`, `fr`, `it`, `pt`, `ja`, `vi`, `zh`, `sv`, `nl`, `ru`, `da`, `hi`, `ar`, `no`, `ro`, `fi`, `ko`, `ur`, `ca`, `he`, `tr`, `yue`, `af` |
| AssemblyAI TTS 1 | `assemblyai/assemblyai-tts-1` | `en`, `es`, `de`, `fr`, `it`, `pt` |

### Usage

To use AssemblyAI, use the `TTS` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="assemblyai/assemblyai-tts-1-1",
        voice="aai-montgomery",
        language="en"
    ),
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "assemblyai/assemblyai-tts-1-1",
        voice: "aai-montgomery",
        language: "en"
    }),
    // ... llm, stt, vad, turnHandling, etc.
});

```

### Parameters

The `inference.TTS` class accepts the following parameters:

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`voice`** _(string)_: The ID of the voice to use. To learn how to choose a voice, see [voices](#voices).

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for the input text. Use a language listed for your model in the [models table](#inference). AssemblyAI doesn't detect the language of the text, so set `language` to match what your LLM produces.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the AssemblyAI TTS API. For the supported fields, see [model parameters](#model-parameters).

In Node.js this parameter is called `modelOptions`.

- **`fallback`** _(string | dict | list)_ (optional): One or more backup models that LiveKit Inference tries, in order, if this model fails. Each entry is a `"provider/model:voice"` string or an object with `model`, `voice`, and optional `extra_kwargs` fields. To learn more, see [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference).

In Node.js the `extra_kwargs` field is called `extraKwargs`.

LiveKit Inference tries [default fallback models](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models) last unless you [opt out](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models-opt-out).

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| word_timestamps | `bool` | `True` | Whether to return per-word timings with the audio. LiveKit uses them for [aligned transcripts](#transcription-timing). |

### Voices

LiveKit Inference supports the voices in the [AssemblyAI voice library](https://www.assemblyai.com/docs/tts/voices). To use a voice, copy its ID from the voice library into your agent session.

Each voice is recorded in one language. A voice can speak any language the model supports, but it keeps the accent of its recording. Pick a voice recorded in the language of your text, and set the [`language`](#parameters) parameter to match.

Voices recorded in English, Spanish, German, French, Italian, or Portuguese work on both models. Voices recorded in any other language work only on the `assemblyai-tts-1-1` model.

> ℹ️ **Custom voices**
> 
> Custom AssemblyAI voices cloned in your own AssemblyAI account aren't available through LiveKit Inference. To use these, use the [AssemblyAI plugin](#plugin).

### String descriptors

As a shortcut, you can also pass a descriptor with the [model ID](#inference) and voice directly to the `tts` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    tts="assemblyai/assemblyai-tts-1-1:aai-montgomery",
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "assemblyai/assemblyai-tts-1-1:aai-montgomery",
    // ... llm, stt, vad, turnHandling, etc.
});

```

## Plugin

LiveKit's plugin support for AssemblyAI lets you connect directly to AssemblyAI's Streaming TTS API with your own API key.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[assemblyai]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-assemblyai@1.x

```

### Authentication

The AssemblyAI plugin requires an [AssemblyAI API key](https://www.assemblyai.com/docs/api-reference/overview#authentication).

Set `ASSEMBLYAI_API_KEY` in your `.env` file.

### Usage

Use AssemblyAI TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import assemblyai

session = AgentSession(
    # Without a model, AssemblyAI runs its default model, assemblyai-tts-1-1
    tts=assemblyai.TTS(
        voice="aai-montgomery",
    ),
    # ... llm, stt, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new AgentSession({
    tts: new assemblyai.TTS({
        model: "assemblyai-tts-1-1",
        voice: "aai-montgomery",
    }),
    // ... llm, stt, etc.
});

```

The plugin keeps a pool of open websocket sessions and reuses them across replies. To open a session before the agent's first reply, call `prewarm()` on the TTS instance.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/assemblyai/index.html#livekit.plugins.assemblyai.TTS) for a complete list of all available parameters.

- **`model`** _(string)_ (optional) - Default: `"assemblyai-tts-1-1"`: The model to synthesize with. To learn which languages each model supports, see the [models table](#inference).

Valid values are `"assemblyai-tts-1-1"`, `"assemblyai-tts-1"`, and `"latest"`.

- **`voice`** _(string)_ (optional) - Default: `Audrey`: The ID of a voice from the [AssemblyAI voice library](https://www.assemblyai.com/docs/tts/voices) or a custom voice cloned in your AssemblyAI account. If you set a `language` other than English and leave out `voice`, AssemblyAI uses its default voice for that language. A custom voice works only in the [data zone](#base_url) where you created it, and only on the models it's paired with.

- **`language`** _(string)_ (optional): The language of the text, as a code such as `"es"` or an English name such as `"spanish"`. AssemblyAI doesn't detect the language, so set it to match what your LLM produces. If you leave it unset, each voice speaks the language of its recording. Chinese codes select Mandarin, except `"yue"`, `"zh-yue"`, `"zh-HK"`, and `"zh-MO"`, which select Cantonese.

- **`sample_rate`** _(int)_ (optional) - Default: `24000`: Output sample rate in Hz. The default is the native rate of the service.

Valid values are `8000`, `16000`, `22050`, `24000`, `44100`, and `48000`.

- **`word_timestamps`** _(bool)_ (optional) - Default: `True`: Whether to request per-word timings. LiveKit uses them for [aligned transcripts](#transcription-timing).

- **`base_url`** _(string)_ (optional) - Default: `"wss://tts.us.assemblyai.com"`: The Streaming TTS host. Set to `"wss://tts.eu.assemblyai.com"` to keep text and audio in the EU data zone.

- **`text_pacing`** _(bool | SentenceStreamPacer)_ (optional) - Default: `False`: Paces sentence requests behind the audio already generated for the stream. Set to `True` to use the default pacer.

To change the voice, language, or model during a session, call `update_options()` (Python) or `updateOptions()` (Node.js). Pass `None` in Python or `null` in Node.js to reset the `voice`, `language`, or `model` parameter to its default. A reply that's already playing keeps its voice until the reply finishes.

## Transcription timing

AssemblyAI TTS returns per-word timings by default, which LiveKit uses to sync the agent's transcript with its speech and to record how much of an interrupted reply the user heard. Set `use_tts_aligned_transcript=True` in your `AgentSession` configuration to use them. To learn more, see [TTS-aligned transcriptions](https://docs.livekit.io/agents/multimodality/text.md#tts-aligned-transcriptions).

In Japanese, Chinese, and Cantonese, AssemblyAI returns a timing for each Han or kana character. With LiveKit Inference and the plugin, the aligned transcript keeps the spacing of your text. For example, the transcript reads `我用iPhone15拍照。`, without a space after every character.

## Additional resources

The following resources provide more information about using AssemblyAI with LiveKit Agents.

- **[AssemblyAI docs](https://www.assemblyai.com/docs/tts/getting-started/quickstart)**: AssemblyAI's docs for Streaming TTS.

- **[AssemblyAI STT](https://docs.livekit.io/agents/models/stt/assemblyai.md)**: Guide to using AssemblyAI STT with LiveKit Agents.

---

This document was rendered at 2026-12-24T14:31:41.074Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/assemblyai.md](https://docs.livekit.io/agents/models/tts/assemblyai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).