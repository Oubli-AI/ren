LiveKit docs › Build Agents › Models › TTS › Additional models › Lokutor

---

# Lokutor TTS plugin guide

> How to use the Lokutor TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Lokutor](https://lokutor.com) as a TTS provider for your voice agents. The Lokutor Versa 2.0 model synthesizes speech in 13 languages, with native-speaker voices for each language.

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

Use Lokutor TTS in an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import lokutor

session = AgentSession(
    tts=lokutor.TTS(
        voice="F1",
        language="es",
    ),
    # ... llm, stt, etc.
)

```

The plugin splits LLM output into sentences, grouping short sentences together, and synthesizes each group as one request. Playback starts after the first group, and each group gets its own prosody.

### Voices

Lokutor has ten voice slots. Female voices are `F1` to `F5`, and male voices are `M1` to `M5`. Most slots have their own native speaker in each language, so the speaker you hear depends on both the `voice` and `language` parameters. For example, `F1` in Spanish is a different person from `F1` in English. Set both parameters to get the speaker you expect. If you set only `voice`, the `language` parameter defaults to `en` and you hear the English speaker for that slot.

Regional Spanish codes such as `es-MX` use the Spain Spanish (`es-ES`) speakers. Dutch, Polish, Romanian, and Russian have only the `F1` and `M1` speakers, and the other female and male slots use those speakers.

You can also pass the ID of a cloned voice that you created in the Lokutor dashboard. Cloned voice IDs begin with `clone_`. To learn more, see [Voices](https://docs.lokutor.com/voices-languages-models#voices) in the Lokutor docs.

### Parameters

This section describes some of the available parameters. For a complete list, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/lokutor/index.html#livekit.plugins.lokutor.TTS).

- **`voice`** _(string)_ (optional) - Default: `F1`: Voice to use for synthesis. Set to a voice slot (`F1` to `F5` or `M1` to `M5`) or a cloned voice ID. To learn more, see [Voices](#voices).

- **`language`** _(string)_ (optional) - Default: `en`: Language of the input text. The plugin sends regional codes such as `es-MX` as the base language, `es`. Unsupported languages return an error. To learn more, see [Voices](#voices).

Valid values are: `en`, `es`, `ca`, `gl`, `eu`, `pt`, `fr`, `it`, `de`, `nl`, `pl`, `ro`, `ru`.

- **`tokenizer`** _(tokenize.SentenceTokenizer)_ (optional): Splits LLM output into sentences for streaming synthesis. Defaults to `tokenize.blingfire.SentenceTokenizer`.

- **`base_url`** _(string)_ (optional) - Default: `wss://api.lokutor.com`: Lokutor API base URL.

- **`api_key`** _(string)_ (optional) - Environment: `LOKUTOR_API_KEY`: Lokutor API key. Required if the environment variable isn't set.

## Additional resources

The following resources provide more information about using Lokutor with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-lokutor/)**: The `livekit-plugins-lokutor` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/lokutor/index.html#livekit.plugins.lokutor.TTS)**: Reference for the Lokutor TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-lokutor)**: View the source or contribute to the LiveKit Lokutor TTS plugin.

- **[Lokutor documentation](https://docs.lokutor.com/guides/livekit-integration)**: Guide to using Lokutor with LiveKit Agents, from the Lokutor docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Lokutor.

---

This document was rendered at 2026-12-24T14:31:41.878Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/lokutor.md](https://docs.livekit.io/agents/models/tts/lokutor.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).