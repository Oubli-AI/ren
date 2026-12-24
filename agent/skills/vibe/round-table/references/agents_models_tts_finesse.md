LiveKit docs › Build Agents › Models › TTS › Additional models › Finesse

---

# Finesse TTS plugin guide

> How to use the Finesse TTS plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Finesse](https://finesse.flamapp.ai/) by Flam as a TTS provider for your voice agents. Finesse streams realtime speech in many languages, including Hindi, Tamil, and other Indian languages, in your own cloned voices or in voices from the Finesse catalog.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[finesse]~=1.9"

```

### Authentication

The Finesse plugin requires a Finesse API key. Create one on the [API keys page](https://finesse.flamapp.ai/dashboard/settings?tab=api-keys) of the Finesse dashboard. The key needs the `tts` scope.

Set `FINESSE_API_KEY` in your `.env` file:

```shell
FINESSE_API_KEY=<your-finesse-api-key>

```

### Usage

Use Finesse TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import finesse

session = AgentSession(
   tts=finesse.TTS(
      voice="<your-voice-id>",
      language="hi",
   ),
   # ... llm, stt, etc.
)

```

When the user interrupts, the plugin cancels the turn on the Finesse server.

### Voices

You must set `voice`. Copy a voice ID from **Voices** in the Finesse dashboard, or list your voices with the [Finesse API](https://docs.finesse.flamapp.ai/voice-api/list-voices). Only voices with status `ready` can synthesize speech.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/finesse/index.html#livekit.plugins.finesse.TTS) for a complete list of all available parameters.

- **`voice`** _(string)_: ID of the Finesse voice to use. To find voice IDs, see [Voices](#voices).

- **`language`** _(string)_ (optional) - Default: `en`: Language to speak, as a language code or name. For example, `"hi"`, `"tamil"`, or `"ar-EG"`. The plugin ignores the region in a language code, except for Arabic regions that select a dialect, such as `"ar-EG"` for Egyptian Arabic.

- **`sample_rate`** _(integer)_ (optional) - Default: `24000`: Output sample rate in Hz. Finesse generates audio at `24000` and converts it to higher rates. Other values raise an error.

Valid values: `8000` for telephony, or `24000` to `48000`.

- **`num_step`** _(integer)_ (optional): Number of inference steps. Fewer steps lower latency, and more steps raise quality. If unset, Finesse uses `32`.

Valid range: `1` to `32`.

- **`guidance_scale`** _(float)_ (optional): Synthesis guidance. If unset, Finesse uses `2.0`.

Valid range: `0` to `10`.

- **`length_scale`** _(float)_ (optional): Speaking rate. Higher values are slower. If unset, Finesse uses `1.0`.

Valid range: greater than `0` and up to `5`.

- **`idle_flush_ms`** _(integer)_ (optional): Time in milliseconds that Finesse waits for new text before it speaks a pending partial sentence. If unset, Finesse uses `800`.

Valid range: `200` to `5000`.

- **`use_direct_session`** _(boolean)_ (optional) - Default: `false`: Connect directly to the synthesis GPU in your account's region for lower first-audio latency. For details, see [Direct sessions](#direct-sessions).

Use `update_options()` to change `voice`, `language`, `num_step`, `guidance_scale`, or `length_scale`. New values apply from the next synthesis.

### Direct sessions

By default, the plugin connects to Finesse through a relay. With `use_direct_session=True`, the plugin opens a short-lived session for the current voice and connects straight to the synthesis GPU in your account's region. Skipping the relay lowers first-audio latency on live calls. For example:

```python
tts = finesse.TTS(voice="<your-voice-id>", use_direct_session=True)

```

The plugin reuses the session across turns and opens a new session automatically when the old one expires. Changing the voice with `update_options()` starts a new session for that voice.

## Additional resources

The following resources provide more information about using Finesse with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-finesse/)**: The `livekit-plugins-finesse` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/finesse/index.html#livekit.plugins.finesse.TTS)**: Reference for the Finesse TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-finesse)**: View the source or contribute to the LiveKit Finesse TTS plugin.

- **[Finesse docs](https://docs.finesse.flamapp.ai/)**: Finesse's full docs site.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Finesse.

---

This document was rendered at 2026-12-24T14:31:41.494Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/finesse.md](https://docs.livekit.io/agents/models/tts/finesse.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).