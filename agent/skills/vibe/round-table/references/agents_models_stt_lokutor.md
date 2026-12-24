LiveKit docs › Build Agents › Models › STT › Additional models › Lokutor

---

# Lokutor STT plugin guide

> How to use the Lokutor STT plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Lokutor](https://lokutor.com) as an STT provider for your voice agents. The Lokutor Conv 2.0 model recognizes nine languages.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[lokutor]~=1.8"

```

### Authentication

The Lokutor plugin requires a Lokutor API key. Create one in the [Lokutor dashboard](https://app.lokutor.com).

Set `LOKUTOR_API_KEY` in your `.env` file:

```shell
LOKUTOR_API_KEY=<your-lokutor-api-key>

```

### Usage

Use Lokutor STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import lokutor

session = AgentSession(
    stt=lokutor.STT(language="es"),
    # ... llm, tts, etc.
)

```

In an `AgentSession`, the plugin streams audio to Lokutor and emits interim transcripts while the user speaks and a final transcript when the utterance ends. To transcribe a single clip in your agent code, call `recognize()` with a list of audio frames.

### Language

Set the `language` parameter whenever you know the language. Lokutor writes the transcript using the conventions of that language, and setting the language improves accuracy for one-word replies. The plugin sends only the base language, so `es-ES` and `es-MX` both select Spanish. If you leave the `language` parameter unset or pass a language that Lokutor doesn't support, Lokutor detects the language.

### Parameters

This section describes some of the available parameters. For a complete list, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/lokutor/index.html#livekit.plugins.lokutor.STT).

- **`language`** _(string)_ (optional): [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) of the input audio. The plugin also accepts regional codes such as `es-ES`. Detected when unset. To learn more, see [Language](#language).

Valid values are: `en`, `es`, `ca`, `gl`, `eu`, `pt`, `fr`, `it`, `de`.

- **`base_url`** _(string)_ (optional) - Default: `wss://api.lokutor.com`: Lokutor API base URL.

- **`api_key`** _(string)_ (optional) - Environment: `LOKUTOR_API_KEY`: Lokutor API key. Required if the environment variable isn't set.

## Additional resources

The following resources provide more information about using Lokutor with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-lokutor/)**: The `livekit-plugins-lokutor` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/lokutor/index.html#livekit.plugins.lokutor.STT)**: Reference for the Lokutor STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-lokutor)**: View the source or contribute to the LiveKit Lokutor STT plugin.

- **[Lokutor documentation](https://docs.lokutor.com/guides/livekit-integration)**: Guide to using Lokutor with LiveKit Agents, from the Lokutor docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Lokutor.

---

This document was rendered at 2026-12-24T14:31:40.264Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/lokutor.md](https://docs.livekit.io/agents/models/stt/lokutor.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).