LiveKit docs › Build Agents › Models › TTS › Additional models › Respeecher

---

# Respeecher TTS plugin guide

> How to use the Respeecher TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Respeecher](https://www.respeecher.com/) as a TTS provider for your voice agents. Respeecher provides English and Ukrainian voices. It requires informed consent from voice owners before using their vocal data, and is a founding partner in the Partnership on AI's [Responsible Practices for Synthetic Media](https://syntheticmedia.partnershiponai.org/).

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[respeecher]~=1.8"

```

### Authentication

The Respeecher plugin requires an API key from [Respeecher](https://www.respeecher.com/).

Set `RESPEECHER_API_KEY` in your `.env` file.

### Usage

Use Respeecher TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.plugins import respeecher

session = AgentSession(
    tts=respeecher.TTS(
        model="/public/tts/en-rt",
        voice_id="samantha",
    ),
    # ... llm, stt, etc.
)

```

### Models

Respeecher provides the following models. Each model has a default voice, used when you don't set `voice_id`.

| Model ID | Language | Default voice |
| --- | --- | --- |
| `/public/tts/en-rt` | English | `samantha` |
| `/public/tts/ua-rt` | Ukrainian | `olesia-conversation` |

### Voice discovery

Each model has a different set of voices. Use the module-level `list_voices` helper to discover the voice IDs available for a model:

```python
from livekit.plugins import respeecher

voices = await respeecher.list_voices(model="/public/tts/en-rt")
for voice in voices:
    print(voice.id)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/v1/livekit/plugins/respeecher) for a complete list of all available parameters.

- **`model`** _(string)_ (optional) - Default: `/public/tts/en-rt`: Respeecher TTS model to use. See the [Models](#models) table for available options.

- **`voice_id`** _(string)_ (optional): ID of the voice to use. Defaults to a model-specific voice (see the [Models](#models) table). Use [`list_voices`](#voice-discovery) to discover the IDs available for the chosen model.

- **`voice_settings`** _(VoiceSettings)_ (optional): Optional voice settings. Set `sampling_params` to control synthesis quality. See the [Respeecher sampling params guide](https://space.respeecher.com/docs/api/tts/sampling-params-guide) for details.

## Additional resources

The following resources provide more information about using Respeecher with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-respeecher/)**: The `livekit-plugins-respeecher` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/v1/livekit/plugins/respeecher)**: Reference for the Respeecher TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-respeecher)**: View the source or contribute to the LiveKit Respeecher TTS plugin.

- **[Respeecher docs](https://space.respeecher.com/docs)**: Respeecher's full docs site.

---

This document was rendered at 2026-12-24T14:31:42.301Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/respeecher.md](https://docs.livekit.io/agents/models/tts/respeecher.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).