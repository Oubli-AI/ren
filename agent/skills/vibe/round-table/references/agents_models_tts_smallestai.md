LiveKit docs › Build Agents › Models › TTS › Additional models › Smallest AI

---

# Smallest AI TTS plugin guide

> How to use the Smallest AI Waves TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use the [Smallest AI](https://smallest.ai/text-to-speech) Waves platform as a TTS provider for your voice agents.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[smallestai]~=1.8"

```

### Authentication

The Smallest AI plugin requires an [API key](https://console.smallest.ai/apikeys).

Set `SMALLEST_API_KEY` in your `.env` file.

### Usage

Use Smallest AI TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.plugins import smallestai

session = AgentSession(
    tts=smallestai.TTS(
        model="lightning_v3.1_pro",
        voice_id="meher",
    ),
    # ... llm, stt, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/smallestai/index.html) for a complete list of all available parameters.

- **`model`** _("lightning_v3.1" | "lightning_v3.1_pro")_ (optional) - Default: `lightning_v3.1_pro`: Model to use. `lightning_v3.1_pro` provides a curated set of American, British, and Indian voices. `lightning_v3.1` is the standard model with 217 voices across 12 languages. For the full list of models and voices, see the [Smallest AI docs](https://docs.smallest.ai/waves/documentation/getting-started/introduction).

- **`voice_id`** _(string)_ (optional): The voice ID for synthesis. Pair Pro voices with `lightning_v3.1_pro` and standard voices with `lightning_v3.1`. Defaults to `meher` for `lightning_v3.1_pro` and `sophia` for `lightning_v3.1`. For the full list of voices, see the [Pro](https://docs.smallest.ai/waves/model-cards/text-to-speech/lightning-v-3-1-pro) and [standard](https://docs.smallest.ai/waves/model-cards/text-to-speech/lightning-v-3-1) model cards.

- **`language`** _(string)_ (optional) - Default: `en`: Language of the synthesized speech. Use `auto` for automatic detection and mid-sentence language switching. `lightning_v3.1_pro` supports `en`, `hi`, and `auto` only.

- **`speed`** _(number)_ (optional) - Default: `1.0`: Speech rate, from `0.5` to `2.0`.

- **`sample_rate`** _(number)_ (optional) - Default: `24000`: Target audio sample rate in Hz. Both models render natively at 44.1 kHz, so requesting `44100` avoids downsampling. Supported rates are 8000, 16000, 24000, and 44100. Match the rate to the rest of your audio pipeline to avoid resampling artifacts.

- **`output_format`** _("pcm" | "mp3" | "wav" | "ulaw" | "alaw")_ (optional) - Default: `pcm`: Encoding format for synthesized audio. Applies to HTTP `synthesize()` calls only. WebSocket streaming, which the agent pipeline uses, always returns PCM.

- **`word_timestamps`** _(bool)_ (optional) - Default: `false`: Request per-word timing over WebSocket streaming. The plugin sends the timings as timed transcript entries with the audio. This parameter doesn't apply to HTTP `synthesize()` calls. Only these English and Hindi voices return word events: `meher`, `devansh`, `kartik`, `maithili`, `liam`, and `avery`.

## Additional resources

The following resources provide more information about using Smallest AI with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-smallestai/)**: The `livekit-plugins-smallestai` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/smallestai/index.html)**: Reference for the Smallest AI TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-smallestai)**: View the source or contribute to the LiveKit Smallest AI TTS plugin.

- **[Smallest AI docs](https://docs.smallest.ai/waves/documentation/getting-started/introduction)**: Smallest AI's Waves TTS docs.

- **[Smallest AI STT](https://docs.livekit.io/agents/models/stt/smallestai.md)**: Guide to the Smallest AI Pulse STT plugin with LiveKit Agents.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Smallest AI TTS.

---

This document was rendered at 2026-12-24T14:31:42.441Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/smallestai.md](https://docs.livekit.io/agents/models/tts/smallestai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).