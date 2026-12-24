LiveKit docs › Build Agents › Models › STT › Additional models › SLNG

---

# SLNG STT plugin guide

> How to use the SLNG STT plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

> ⚠️ **Deprecated**
> 
> The SLNG service is shutting down, and LiveKit Agents no longer includes the SLNG plugin. Browse [other STT models](https://docs.livekit.io/agents/models/stt.md) instead.

## Overview

SLNG is a third-party gateway that proxies STT requests to underlying providers (such as Deepgram and Sarvam) through a unified API. The plugin streams audio to the gateway over WebSocket through SLNG's Unmute Bridge, and routes requests across regions using a single API key.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[slng]~=1.8"

```

### Authentication

The SLNG plugin requires a SLNG API key.

Set `SLNG_API_KEY` in your `.env` file.

### Usage

Use SLNG STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md). Pass a model identifier or a `connections` fallback chain.

```python
from livekit.plugins import slng

session = AgentSession(
   stt=slng.STT(
      model="deepgram/nova:3",
   ),
   # ... llm, tts, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/slng/index.html) for a complete list of all available parameters.

- **`api_key`** _(string)_ (optional) - Environment: `SLNG_API_KEY`: SLNG API key. Required if the environment variable isn't set.

- **`model`** _(string)_ (optional): The SLNG model identifier in `<provider>/<model>[:variant]` format. You must provide either `model` or `connections`.

- **`connections`** _(list[str | STTConnectionConfig])_ (optional): An ordered fallback chain. Each entry is a model identifier, a bridge endpoint URL, or an `STTConnectionConfig`. The plugin uses the first entry as the primary and falls back to a later entry when a connection fails, replaying buffered audio onto the new connection.

- **`provider_api_key`** _(string)_ (optional): Forwards a provider credential to the gateway as the `X-Slng-Provider-Key` header, so you can use your own key with external providers.

- **`slng_base_url`** _(string)_ (optional) - Default: `api.slng.ai`: The SLNG gateway host. Override this only if you need to use a custom deployment.

- **`region_override`** _(string | list[str])_ (optional): Pin requests to one or more SLNG regions, as a single region code or a priority-ordered list. Sent to the gateway as the `X-Region-Override` header.

- **`world_part_override`** _(string)_ (optional): Constrain routing to a broad geographic zone (for example, `eu`, `na`, or `ap`) when an exact region isn't required. Sent to the gateway as the `X-World-Part-Override` header. `region_override` takes precedence if you set both.

- **`language`** _(string)_ (optional) - Default: `en`: Language code for the input audio. The plugin sends this value to the model as given, so use the exact code the model expects (for example, BCP-47 `hi-IN` for Sarvam). Supported values depend on the selected model.

- **`final_timeout_s`** _(float | None)_ (optional) - Default: `None`: Sets a watchdog timeout, in seconds. If a provider stalls without returning a final transcript, the plugin recovers the stream instead of waiting indefinitely. Disabled by default. The watchdog starts only when the plugin is notified that the user stopped speaking, so it has no effect unless you configure [end-of-turn finalization](#end-of-turn-finalization).

### End-of-turn finalization

For the lowest turn latency, tell the plugin when the user stops speaking. It then signals the gateway to finalize immediately, so the provider returns the final transcript instead of waiting for its own endpointing. Attach the STT to your session:

```python
stt = slng.STT(model="deepgram/nova:3")
session = AgentSession(
   stt=stt,
   # ... llm, tts, etc.
)

stt.attach_to_session(session)

```

Or forward the user state change yourself:

```python
@session.on("user_state_changed")
def _on_user_state_changed(ev):
    stt.notify_user_state(ev.new_state)

```

### Updating options

To change recognition options during a session, call `update_options`. It accepts `language`, `enable_partial_transcripts`, `enable_diarization`, `buffer_size_seconds`, and the VAD parameters (`vad_threshold`, `vad_min_silence_duration_ms`, `vad_speech_pad_ms`). Changes propagate to the active recognition stream:

```python
session.stt.update_options(vad_threshold=0.6)

```

### Plugin events

The plugin emits `slng_event` notifications for gateway session IDs and fallback activity. Each event is a `PluginEvent` with `name`, `component`, `level`, and `data` fields.

```python
stt = slng.STT(model="deepgram/nova:3")

@stt.on("slng_event")
def _on_slng_event(ev):
    print(f"{ev.component} {ev.name}: {ev.data}")

```

## Additional resources

The following resources provide more information about using SLNG with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-slng/)**: The `livekit-plugins-slng` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/slng/index.html)**: Reference for the SLNG plugin.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and SLNG.

- **[SLNG TTS](https://docs.livekit.io/agents/models/tts/slng.md)**: Guide to the SLNG TTS plugin with LiveKit Agents.

---

This document was rendered at 2026-12-24T14:31:40.637Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/slng.md](https://docs.livekit.io/agents/models/stt/slng.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).