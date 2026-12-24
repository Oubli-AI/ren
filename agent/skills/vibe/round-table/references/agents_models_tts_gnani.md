LiveKit docs › Build Agents › Models › TTS › Additional models › Gnani

---

# Gnani TTS plugin guide

> How to use the Gnani TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Gnani](https://gnani.ai/) as a TTS provider for your voice agents. Gnani provides low-latency, natural-sounding speech synthesis for Indian languages, with batch and streaming synthesis over REST, Server-Sent Events (SSE), and WebSocket.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[gnani]~=1.8"

```

### Authentication

The Gnani plugin requires a [Gnani API key](https://app.gnani.ai/).

Set `GNANI_API_KEY` in your `.env` file:

```shell
GNANI_API_KEY=<your-gnani-api-key>

```

### Usage

Use Gnani TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import gnani

session = AgentSession(
   tts=gnani.TTS(
      voice="Pranav",
      model="timbre-v2.0",
      sample_rate=16000,
   ),
   # ... llm, stt, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/gnani/index.html#livekit.plugins.gnani.TTS) for a complete list of all available parameters.

- **`voice`** _(string)_ (optional) - Default: `Pranav`: Voice to use for synthesis. The available voices depend on the model you select. `timbre-v2.0` offers four voices: `Pranav`, `Kaveri`, `Shubhra`, and `Deepak`. `timbre-v2.5` offers 42 voices across Hindi, English, Tamil, Telugu, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, and Hinglish (for example, `Nalini` or `Arjun`). Pass a voice that belongs to the model you set. For the authoritative list, see [Available voices](https://docs.gnani.ai/api/TTS/tts-inference#available-voices) in the Gnani docs.

- **`model`** _(string)_ (optional) - Default: `timbre-v2.0`: The Gnani TTS model to use. One of `timbre-v2.0` or `timbre-v2.5`. Each model has its own voice catalog, so set `voice` to match. The `language` parameter is only honored by `timbre-v2.5`.

- **`language`** _(string)_ (optional) - Default: `None`: Language code for the generated speech, honored by the `timbre-v2.5` model only. Supported values: `auto`, `bn-IN`, `en-IN`, `gu-IN`, `hi-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `pa-IN`, `ta-IN`, `te-IN`. Use `auto` to detect the language from the input text. For the authoritative list, see [Supported languages](https://docs.gnani.ai/api/TTS/tts-inference#supported-languages) in the Gnani docs.

- **`sample_rate`** _(integer)_ (optional) - Default: `16000`: Output sample rate in Hz. Supported values: `8000`, `16000`, `22050`, `44100`.

- **`encoding`** _(string)_ (optional) - Default: `linear_pcm`: Output audio encoding. Supported values: `linear_pcm`, `oggopus`.

- **`container`** _(string)_ (optional) - Default: `wav`: Output audio container. Supported values: `raw`, `mp3`, `wav`, `ogg`.

- **`num_channels`** _(integer)_ (optional) - Default: `1`: Number of audio channels in the output.

- **`bitrate`** _(string)_ (optional) - Default: `None`: Audio bitrate for compressed output formats. Supported values: `96k`, `128k`, `192k`. Only applies to the `mp3` and `ogg` containers.

- **`synthesize_method`** _(string)_ (optional) - Default: `rest`: Transport used for batch synthesis through `synthesize()`. One of `rest` (single-request HTTP), `sse` (chunked Server-Sent Events for lower latency), or `websocket` (lowest latency). Realtime streaming through `stream()` always uses WebSocket, regardless of this setting.

## Additional resources

The following resources provide more information about using Gnani with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-gnani/)**: The `livekit-plugins-gnani` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/gnani/index.html#livekit.plugins.gnani.TTS)**: Reference for the Gnani TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-gnani)**: View the source or contribute to the LiveKit Gnani TTS plugin.

- **[Gnani site](https://gnani.ai/)**: Gnani's official site and product documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Gnani.

- **[Gnani STT](https://docs.livekit.io/agents/models/stt/gnani.md)**: Guide to the Gnani STT plugin with LiveKit Agents.

---

This document was rendered at 2026-12-24T14:31:41.624Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/gnani.md](https://docs.livekit.io/agents/models/tts/gnani.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).