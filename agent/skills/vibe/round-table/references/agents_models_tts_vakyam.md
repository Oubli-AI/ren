LiveKit docs › Build Agents › Models › TTS › Additional models › Vakyam

---

# Vakyam TTS plugin guide

> How to use the Vakyam TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Vakyam AI](https://vakyam.ai/) as a TTS provider for your voice agents. Vakyam's Raaga 1 model provides natural, low-latency speech synthesis for Indian languages, with realtime streaming over WebSocket and one-shot synthesis over HTTP streaming.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[vakyam]~=1.8"

```

### Authentication

The Vakyam plugin requires a [Vakyam API key](https://dashboard.vakyam.ai/api-keys).

Set `VAKYAM_API_KEY` in your `.env` file:

```shell
VAKYAM_API_KEY=<your-vakyam-api-key>

```

### Usage

Use Vakyam TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import vakyam

session = AgentSession(
   tts=vakyam.TTS(
      model="raaga-v1",
      voice="Archana",
      language="ta-IN",
      sample_rate=24000,
   ),
   # ... llm, stt, etc.
)

```

Realtime streaming through `stream()` uses Vakyam's WebSocket API and sentence-tokenizes LLM output, because Vakyam synthesizes one complete sentence per request. One-shot synthesis through `synthesize()` uses HTTP streaming. WebSocket connections are pooled and reused across agent turns. On interruption, the plugin cancels the active utterance and returns the connection to the pool, so the next turn starts without reconnecting.

### Voices

Vakyam voices are identified by a preset name, such as `Archana`, and the same voice can speak across supported languages. List the available voices with the [Vakyam voices API](https://docs.vakyam.ai/api-reference/voices), or pass a custom voice ID beginning with `vc_` to the `voice` parameter. To learn more, see [Voices & languages](https://docs.vakyam.ai/concepts/voices-and-languages) in the Vakyam docs.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/vakyam/index.html#livekit.plugins.vakyam.TTS) for a complete list of all available parameters.

- **`model`** _(string)_ (optional) - Default: `raaga-v1`: The Vakyam TTS model to use. Currently `raaga-v1`.

- **`voice`** _(string)_ (optional) - Default: `Archana`: Voice to use for synthesis. Set to a preset voice name or a custom voice ID beginning with `vc_`. See [Voices](#voices) to find voice names.

- **`language`** _(string)_ (optional) - Default: `ta-IN`: Language code for the input text. Supported values: `bn-IN`, `en-IN`, `gu-IN`, `hi-IN`, `kn-IN`, `mr-IN`, `ta-IN`, `te-IN`.

- **`sample_rate`** _(integer)_ (optional) - Default: `24000`: Output PCM sample rate in Hz. Supported values: `8000`, `16000`, `24000`, `48000`.

- **`speed`** _(float)_ (optional) - Default: `1.0`: Speaking rate multiplier from `0.5` to `2.0`, where `1.0` is normal speed.

- **`base_url`** _(string)_ (optional) - Default: `https://api.vakyam.ai`: Vakyam API base URL.

- **`tokenizer`** _(tokenize.SentenceTokenizer)_ (optional): Sentence tokenizer used to split LLM output for streaming synthesis. Defaults to LiveKit's built-in sentence tokenizer.

Use `update_options()` to change `model`, `voice`, `language`, `sample_rate`, or `speed` for streams created after the call.

## Additional resources

The following resources provide more information about using Vakyam with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-vakyam/)**: The `livekit-plugins-vakyam` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/vakyam/index.html#livekit.plugins.vakyam.TTS)**: Reference for the Vakyam TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-vakyam)**: View the source or contribute to the LiveKit Vakyam TTS plugin.

- **[Vakyam docs](https://docs.vakyam.ai/)**: Vakyam's full docs site.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Vakyam.

---

This document was rendered at 2026-12-24T14:31:42.804Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/vakyam.md](https://docs.livekit.io/agents/models/tts/vakyam.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).