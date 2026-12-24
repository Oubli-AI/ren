LiveKit docs › Build Agents › Models › STT › Meta

---

# Meta Muse Voice Transcribe STT

> How to use Meta Muse Voice Transcribe with LiveKit Agents.

## Overview

[Meta Muse Voice Transcribe](https://dev.meta.ai/docs/speech-to-text) speech-to-text is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Meta plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#stt).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Muse Voice Transcribe without a separate Meta API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Languages | EU endpoint |
| -------- | -------- | --------- | ------ |
| Muse Voice Transcribe 1.0 | `meta/muse-voice-transcribe-1.0` | `ar`, `bn`, `de`, `en`, `es`, `fr`, `he`, `hi`, `id`, `it`, `ja`, `kn`, `ko`, `mr`, `ms`, `nl`, `pl`, `pt`, `ta`, `te`, `th`, `tl`, `tr`, `vi`, `zh` |  |

### Usage

To use Muse Voice Transcribe, use the `STT` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="meta/muse-voice-transcribe-1.0",
        language="en",
        extra_kwargs={
            "keywords": ["LiveKit", "Muse"],
        },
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
        model: "meta/muse-voice-transcribe-1.0",
        language: "en",
        modelOptions: {
            keywords: ["LiveKit", "Muse"],
        },
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

```

### Parameters

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) to bias recognition toward. If not set, the model detects the language. The model can still transcribe other supported languages.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to Muse Voice Transcribe. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Type | Notes |
| --- | --- | --- |
| keywords | `list[str]` | Names or domain-specific vocabulary to guide spelling. Up to 1,000 keywords of up to 200 characters each. |
| language_bias | `list[str]` | Languages to bias recognition toward, as language codes such as `es` or names such as `Spanish`. Up to 25 entries. For supported languages, see the [models table](#inference). If you also set `language`, it's added to this list. |
| diarize | `bool` | Whether to identify and label individual speakers in the transcript. |

### String descriptors

As a shortcut, you can also pass a [model ID](#inference) string directly to the `stt` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    stt="meta/muse-voice-transcribe-1.0:en",
    # ... llm, tts, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "meta/muse-voice-transcribe-1.0:en",
    // ... llm, tts, vad, turnHandling, etc.
});

```

## Plugin

LiveKit's plugin support for Meta lets you connect directly to Muse Voice Transcribe with your own API key. The plugin streams mono PCM16 audio at 24 kHz over a WebSocket and returns cumulative interim transcripts with server-side endpointing.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[meta]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-meta@1.x

```

### Authentication

The Meta plugin requires a [Meta Model API key](https://dev.meta.ai/).

Set `MODEL_API_KEY` in your `.env` file:

```shell
MODEL_API_KEY=<your-meta-model-api-key>

```

The plugin resolves the key from the `api_key` parameter first, then `MODEL_API_KEY`, then `META_API_KEY`.

### Usage

Use Meta STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import meta

session = AgentSession(
    stt=meta.STT(
        keywords=["LiveKit", "Muse"],
        language_bias=["English"],
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as meta from '@livekit/agents-plugin-meta';

const session = new voice.AgentSession({
    stt: new meta.STT({
        keywords: ['LiveKit', 'Muse'],
        languageBias: ['English'],
    }),
    // ... llm, tts, etc.
});

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/meta/index.html#livekit.plugins.meta.STT) for a complete list of all available parameters.

Parameters are named below as they appear in Python. In Node.js, pass them to the `STT` constructor using their camelCase names (for example, `apiKey`, `languageBias`).

- **`api_key`** _(string)_ (optional) - Environment: `MODEL_API_KEY`: Meta Model API key. Required if the environment variable isn't set.

- **`model`** _(string)_ (optional) - Default: `muse-voice-transcribe-1.0`: Muse Voice Transcribe model to use.

- **`url`** _(string)_ (optional) - Default: `wss://api.meta.ai/v1/asr/realtime`: Realtime Muse ASR WebSocket endpoint. Must use `wss://`.

- **`keywords`** _(list[str])_ (optional): Recognition keywords, such as names or domain-specific vocabulary, to guide spelling. Sent during the initial handshake and can't be changed on an active stream.

- **`language_bias`** _(list[str])_ (optional): Languages to bias speech recognition toward. Omit it for automatic language detection. Sent during the initial handshake and can't be changed on an active stream. Supported names are Arabic, Bengali, Dutch, English, French, German, Hebrew, Hindi, Indonesian, Italian, Japanese, Kannada, Korean, Malay, Mandarin Chinese, Marathi, Polish, Portuguese, Spanish, Tagalog, Tamil, Telugu, Thai, Turkish, and Vietnamese.

> ℹ️ **Per-stream language bias**
> 
> Set `language` per stream to add a single bias to that stream only. It accepts a supported language name or a [language code](https://docs.livekit.io/agents/models/stt.md#language-codes) or locale such as `en-US`, `pt-BR`, or `zh-CN`, which the plugin maps to the corresponding name.

**Python**:

```python
stream = stt.stream(language="en-US")

```

---

**Node.js**:

```typescript
const stream = stt.stream({ language: 'en-US' });

```

### Limitations

Muse realtime sessions have a maximum duration of 60 minutes. The plugin reports a provider connection close instead of automatically rotating to a new stream, so start a new stream to continue. Connected streams must keep sending realtime PCM, including silence. Batch recognition, diarization, detected-language metadata, and keyterm updates on an active stream aren't supported.

## Additional resources

The following resources provide more information about using Meta with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-meta/)**: The `livekit-plugins-meta` package on PyPI.

- **[Node.js package](https://www.npmjs.com/package/@livekit/agents-plugin-meta)**: The `@livekit/agents-plugin-meta` package on npm.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/meta/index.html#livekit.plugins.meta.STT)**: Reference for the Meta STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-meta)**: View the source or contribute to the LiveKit Meta STT plugin.

- **[Meta docs](https://dev.meta.ai/docs/api-reference/voice/realtime)**: Muse realtime speech-to-text API documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Meta.

---

This document was rendered at 2026-12-24T14:31:40.319Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/meta.md](https://docs.livekit.io/agents/models/stt/meta.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).