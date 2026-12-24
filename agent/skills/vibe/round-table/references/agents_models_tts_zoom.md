LiveKit docs › Build Agents › Models › TTS › Additional models › Zoom

---

# Zoom TTS plugin guide

> How to use the Zoom TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Zoom TTS](https://developers.zoom.us/docs/ai-services/tts/) as a TTS provider for your voice agents. Zoom streams the audio for each request back during synthesis, so playback starts before synthesis finishes. Zoom TTS supports US English input.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[zoom-ai]~=1.9.1"

```

### Authentication

The Zoom TTS plugin requires a Zoom AI Services API key with the Text-to-Speech permissions. Sign in to [Zoom AI Services](https://www.zoom.ai/), choose your project, and create the key under **Configure** → **API Keys**. To learn more, see Zoom's [credentials guide](https://developers.zoom.us/docs/ai-services/auth/).

Set `ZOOM_AI_API_KEY` in your `.env` file:

```shell
ZOOM_AI_API_KEY=<your-zoom-ai-api-key>

```

### Usage

Use Zoom TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    tts=zoom_ai.TTS(voice="ava"),
    # ... llm, stt, etc.
)

```

`AgentSession` sends Zoom TTS one sentence at a time. When the user interrupts the agent, the plugin closes the request, which stops synthesis on the Zoom server.

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/index.html#livekit.plugins.zoom_ai.TTS).

- **`voice`** _(string)_ (optional) - Default: `jenna`: ID of the Zoom voice to use. For the voices and their accents, see [Language and voices](https://developers.zoom.us/docs/ai-services/tts/#language-and-voices).

Valid values include `"alex"`, `"ariel"`, `"ava"`, `"brooke"`, `"hazel"`, `"jenna"`, `"mark"`, `"reid"`, `"scott"`, and `"tony"`.

- **`speed`** _(float)_ (optional) - Default: `None`: Speaking rate multiplier. If unset, the voice speaks at its normal rate.

Valid range: `0.5` to `2.0`.

- **`volume`** _(float)_ (optional) - Default: `None`: Volume multiplier. If unset, the voice uses its normal volume.

Valid range: greater than `0` and up to `10`.

Use `update_options()` to change `voice`, `speed`, or `volume`. New values apply from the next sentence.

## Additional resources

The following resources provide more information about using Zoom TTS with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-zoom-ai/)**: The `livekit-plugins-zoom-ai` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/index.html#livekit.plugins.zoom_ai.TTS)**: Reference for the Zoom TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-zoom-ai)**: View the source or contribute to the LiveKit Zoom AI plugin.

- **[Zoom TTS docs](https://developers.zoom.us/docs/ai-services/tts/)**: Zoom's Text-to-Speech API docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Zoom TTS.

- **[Zoom Scribe STT](https://docs.livekit.io/agents/models/stt/zoom.md)**: Use Zoom Scribe for speech-to-text in an `AgentSession`.

- **[Zoom Voice Agent](https://docs.livekit.io/agents/models/realtime/zoom.md)**: Use the Zoom Voice Agent realtime model in an `AgentSession`.

---

This document was rendered at 2026-12-24T14:31:42.722Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/zoom.md](https://docs.livekit.io/agents/models/tts/zoom.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).