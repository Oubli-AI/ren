LiveKit docs › Build Agents › Models › TTS › Additional models › Speechify

---

# Speechify TTS plugin guide

> How to use the Speechify TTS plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [Speechify](https://speechify.com) as a TTS provider for your voice agents.

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[speechify]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-speechify@1.x

```

### Authentication

The Speechify plugin requires a [Speechify API key](https://platform.speechify.ai/api-keys).

Set `SPEECHIFY_API_KEY` in your .env file.

### Usage

Use Speechify TTS within an AgentSession or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import speechify

session = AgentSession(
   tts=speechify.TTS(
      model="simba-3.5",
      voice_id="dominic_32",
   )
   # ... llm, stt, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as speechify from '@livekit/agents-plugin-speechify';

const session = new voice.AgentSession({
   tts: new speechify.TTS({
      model: 'simba-3.5',
      voiceId: 'dominic_32',
   }),
   // ... llm, stt, etc.
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference links in the [Additional resources](#additional-resources) section for a complete list of all available parameters.

- **`voice_id`** _(string)_ (optional) - Default: `dominic_32`: ID of the voice to use for synthesizing speech. The voice must support the selected model. Voice IDs with a `_32` suffix belong to the `simba-3.2` voice roster. In Python, use the `list_voices()` method to list available voices. To learn more, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/speechify/index.html#livekit.plugins.speechify.TTS.list_voices).

In Node.js this parameter is called `voiceId`.

- **`model`** _(string)_ (optional) - Default: `simba-3.2`: ID of the model to use for generation. Use `simba-3.5`, the recommended model, for English and 47 other languages. Set `language` to match your input text. `simba-3.2` (English only) and `simba-3.0` remain available. The legacy Simba 1.6 models, `simba-english` and `simba-multilingual`, are retired for new Speechify integrations. To learn more, see [supported models](https://docs.speechify.ai/build/guides/concepts/models).

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for the input text. For the full list, see [supported languages](https://docs.speechify.ai/build/guides/text-to-speech/language-support).

- **`loudness_normalization`** _(boolean)_ (optional): Determines whether to normalize the audio loudness to a standard level. When enabled, the plugin normalizes the output to an integrated loudness of -14 LUFS, a true peak of -2 dBTP, and a loudness range of 7 LU. When turned off, the output keeps the original loudness of the selected voice, which can vary significantly and be too quiet or too loud. Enabling loudness normalization can increase latency due to additional processing required for audio level adjustments.

In Node.js this parameter is called `loudnessNormalization`.

- **`text_normalization`** _(boolean)_ (optional): Determines whether to normalize the text. If enabled, it transforms numbers, dates, and similar values into words. For example, "55" is normalized into "fifty five". This can increase latency due to additional processing required for text normalization.

In Node.js this parameter is called `textNormalization`.

## Customizing pronunciation

Speechify supports custom pronunciation with Speech Synthesis Markup Language (SSML), an XML-based markup language that gives you granular control over speech output. With SSML, you can leverage XML tags to craft audio content that delivers a more natural and engaging listening experience. To learn more, see [SSML](https://docs.speechify.ai/build/guides/text-to-speech/ssml).

## Transcription timing

Speechify TTS supports aligned transcription forwarding, which improves transcription synchronization in your frontend. In Python, set `use_tts_aligned_transcript=True` in your `AgentSession` configuration to enable this feature. In Node.js, the `useTtsAlignedTranscript` option defaults to `true`. To learn more, see [the docs](https://docs.livekit.io/agents/multimodality/text.md#tts-aligned-transcriptions).

## Additional resources

The following resources provide more information about using Speechify with LiveKit Agents.

- **[Speechify docs](https://docs.speechify.ai/build/guides/welcome)**: Speechify docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Speechify TTS.

---

This document was rendered at 2026-12-24T14:31:42.577Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/speechify.md](https://docs.livekit.io/agents/models/tts/speechify.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).