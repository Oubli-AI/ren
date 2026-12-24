LiveKit docs › Build Agents › Models › TTS › Additional models › Mistral AI

---

# Mistral TTS plugin guide

> How to use the Mistral TTS plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [Voxtral](https://mistral.ai/news/voxtral-tts) as a TTS provider for your voice agents.

### Installation

Install the LiveKit Mistral AI plugin from PyPI or npm:

**Python**:

```shell
uv add "livekit-agents[mistralai]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-mistralai

```

### Authentication

The Mistral plugin requires a [Mistral AI API key](https://console.mistral.ai/api-keys).

Set `MISTRAL_API_KEY` in your `.env` file.

### Usage

Use Mistral TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import mistralai

session = AgentSession(
    tts=mistralai.TTS(
        model="voxtral-mini-tts-3",
        voice="voice_447",
    ),
    # ... llm, stt, etc.
)

```

---

**Node.js**:

```typescript
import * as mistralai from '@livekit/agents-plugin-mistralai';

const session = new voice.AgentSession({
    tts: new mistralai.TTS({
    }),
    // ... llm, stt, etc.
});

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/mistralai#livekit.plugins.mistralai.TTS) for a complete list of all available parameters.

- **`model`** _(TTSModels | string)_ (optional) - Default: `voxtral-mini-tts-3`: Voxtral TTS model to use. To learn more, see [TTS model options](https://docs.mistral.ai/models/model-cards/voxtral-tts-26-03).

- **`voice`** _(TTSVoices | string)_ (optional) - Default: `en_paul_neutral`: Voxtral TTS voice to use. Voxtral 3 adds multilingual voices named `voice_<n>` (for example, `voice_447` for an American English voice) and still accepts the older voices. Earlier models only accept the older voices. For the full list, see `TTSVoxtral3Voices` in the [plugin source](https://github.com/livekit/agents/blob/main/livekit-plugins/livekit-plugins-mistralai/livekit/plugins/mistralai/models.py).

- **`ref_audio`** _(str)_ (optional): Base64-encoded audio sample (3–25 seconds) for zero-shot voice cloning. Mutually exclusive with `voice`.

- **`response_format`** _(RESPONSE_FORMAT)_ (optional) - Default: `mp3`: The audio format of synthesized speech: `mp3`, `wav`, `pcm`, `opus`, or `flac`. Ignored when `use_realtime` is enabled, which always streams PCM.

- **`expressiveness`** _(float)_ (optional): Available in:
- [ ] Node.js
- [x] Python

Controls how expressive the speech is. Only supported by Voxtral 3.

Valid range: 1–5.

- **`phoneme_hints`** _(dict[str, list[str]])_ (optional): Available in:
- [ ] Node.js
- [x] Python

Pronunciation hints that map a case-sensitive word to its ordered list of International Phonetic Alphabet (IPA) phones, for example `{"tomato": ["t", "ə", "m", "ɑ", "t", "oʊ"]}`. Only supported by Voxtral 3, and not with `use_realtime`.

- **`use_realtime`** _(bool)_ (optional) - Default: `False`: Available in:
- [ ] Node.js
- [x] Python

Stream speech over the realtime websocket API while the LLM generates text, instead of synthesizing it sentence by sentence over HTTP. Only supported by Voxtral 3. To learn more, see [Realtime streaming](#realtime-streaming).

## Realtime streaming

Available in:
- [ ] Node.js
- [x] Python

By default, the plugin synthesizes text over HTTP one sentence at a time. Speech starts as soon as the first sentence of the LLM reply is complete. Set `use_realtime=True` to stream text to Voxtral 3 over a websocket as the LLM generates it. The plugin keeps a pool of connections and reuses them across requests.

```python
from livekit.plugins import mistralai

tts = mistralai.TTS(
    model="voxtral-mini-tts-3",
    use_realtime=True,
)

```

In realtime mode, audio is always PCM and `phoneme_hints` isn't supported. The plugin splits longer replies into multiple requests automatically. A single realtime request can't exceed about 3,500 characters.

## Additional resources

The following resources provide more information about using Mistral with LiveKit Agents.

- **[Mistral docs](https://docs.mistral.ai/capabilities/audio/)**: Mistral audio documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Mistral TTS.

---

This document was rendered at 2026-12-24T14:31:42.137Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/mistralai.md](https://docs.livekit.io/agents/models/tts/mistralai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).