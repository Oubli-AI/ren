LiveKit docs › Build Agents › Models › TTS › Additional models › SLNG

---

# SLNG TTS plugin guide

> How to use the SLNG TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

> ⚠️ **Deprecated**
> 
> The SLNG service is shutting down, and LiveKit Agents no longer includes the SLNG plugin. Browse [other TTS models](https://docs.livekit.io/agents/models/tts.md) instead.

## Overview

SLNG is a third-party gateway that proxies TTS requests to underlying providers (such as Deepgram and Rime) through a unified API. The plugin streams synthesized audio over WebSocket through SLNG's Unmute Bridge, and routes requests across regions using a single API key.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[slng]~=1.8"

```

### Authentication

The SLNG plugin requires a SLNG API key.

Set `SLNG_API_KEY` in your `.env` file.

### Usage

Use SLNG TTS in an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md). Pass a model identifier or a `connections` fallback chain, along with a `voice`.

```python
from livekit.plugins import slng

session = AgentSession(
   tts=slng.TTS(
      model="deepgram/aura:2",
      voice="aura-2-thalia-en",
   ),
   # ... llm, stt, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/slng/index.html) for a complete list of all available parameters.

- **`api_key`** _(string)_ (optional) - Environment: `SLNG_API_KEY`: SLNG API key. Required if the environment variable isn't set.

- **`model`** _(string)_ (optional): The SLNG model identifier in `<provider>/<model>[:variant]` format. You must provide either `model` or `connections`.

- **`voice`** _(string)_: The provider-native voice identifier to synthesize with. Valid values depend on the selected model and provider.

- **`connections`** _(list[str | TTSConnectionConfig])_ (optional): An ordered fallback chain. Each entry is a model identifier, a bridge endpoint URL, or a `TTSConnectionConfig`. The plugin uses the first entry as the primary and falls back to later entries before the first audio of a segment.

- **`provider_api_key`** _(string)_ (optional): Forwards a provider credential to the gateway as the `X-Slng-Provider-Key` header, so you can use your own key with external providers.

- **`slng_base_url`** _(string)_ (optional) - Default: `api.slng.ai`: The SLNG gateway host. Override this only if you need to use a custom deployment.

- **`region_override`** _(string | list[str])_ (optional): Pin requests to one or more SLNG regions, as a single region code or a priority-ordered list. Sent to the gateway as the `X-Region-Override` header.

- **`world_part_override`** _(string)_ (optional): Constrain routing to a broad geographic zone (for example, `eu`, `na`, or `ap`) when an exact region isn't required. Sent to the gateway as the `X-World-Part-Override` header. `region_override` takes precedence if you set both.

- **`language`** _(string)_ (optional) - Default: `en`: Language code for the input text. The plugin sends this value to the model as given, so use the exact code the model expects (for example, a BCP-47 code such as `es-ES`). Supported values depend on the selected model.

- **`speed`** _(float)_ (optional) - Default: `1.0`: Speed multiplier for the generated audio.

### Updating options

To change synthesis options during a session, call `update_options`. It accepts `voice`, `language`, and `speed`. Changes close the current connection pool and take effect on the next utterance:

```python
session.tts.update_options(speed=1.25)

```

### Plugin events

The plugin emits `slng_event` notifications for gateway session IDs and fallback activity. Each event is a `PluginEvent` with `name`, `component`, `level`, and `data` fields.

```python
tts = slng.TTS(model="deepgram/aura:2", voice="aura-2-thalia-en")

@tts.on("slng_event")
def _on_slng_event(ev):
    print(f"{ev.component} {ev.name}: {ev.data}")

```

## Additional resources

The following resources provide more information about using SLNG with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-slng/)**: The `livekit-plugins-slng` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/slng/index.html)**: Reference for the SLNG plugin.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and SLNG.

- **[SLNG STT](https://docs.livekit.io/agents/models/stt/slng.md)**: Guide to the SLNG STT plugin with LiveKit Agents.

---

This document was rendered at 2026-12-24T14:31:42.434Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/slng.md](https://docs.livekit.io/agents/models/tts/slng.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).