LiveKit docs › Build Agents › Models › STT › Additional models › Zoom

---

# Zoom Scribe STT plugin guide

> How to use the Zoom Scribe STT plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Zoom Scribe](https://developers.zoom.us/docs/ai-services/scribe/) as an STT provider for your voice agents. It supports both Scribe modes:

- **Live** (default): streaming over WebSocket. Scribe detects the end of each turn and returns its final transcript.
- **Fast**: one HTTP request per utterance, segmented by a VAD.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[zoom-ai]~=1.8"

```

### Authentication

The Zoom Scribe plugin requires a Zoom AI Services API key. Create one in [Zoom Platform Studio](https://platform.zoom.us/) under **Credentials** → **API Keys**, with the Scribe permissions.

Set `ZOOM_AI_API_KEY` in your `.env` file:

```shell
ZOOM_AI_API_KEY=<your-zoom-ai-api-key>

```

### Usage

Use Zoom Scribe STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

With Scribe Live, let the STT drive turn detection:

```python
from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    stt=zoom_ai.STT(language="en-US"),
    turn_handling={"turn_detection": "stt"},
    # ... llm, tts, etc.
)

```

With Scribe Fast, the plugin sends each utterance to Zoom after the user stops speaking. `AgentSession` uses its default VAD to detect where each utterance ends:

```python
from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    stt=zoom_ai.STT(mode="fast"),
    # ... llm, tts, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/index.html) for a complete list. For what each Scribe feature does, and its availability, see the [Scribe docs](https://developers.zoom.us/docs/ai-services/scribe/).

- **`mode`** _(string)_ (optional) - Default: `live`: Selects the Scribe mode. Live mode streams audio over WebSocket. Fast mode sends one request per utterance.

Valid values are `"live"` and `"fast"`.

- **`language`** _(string)_ (optional) - Default: `en-US`: Sets the recognition language. If Scribe doesn't list a regional variant, the plugin uses the locale of its base language. For example, `en-GB` becomes `en-US`. To learn more, see [supported languages](https://developers.zoom.us/docs/ai-services/scribe/speech-configuration/).

- **`model`** _(string)_ (optional) - Default: `None`: Sets the Scribe recognition model. If not set, Scribe uses its default model.

- **`language_detection`** _(string)_ (optional) - Default: `None`: Sets the Scribe language detection mode. Live mode supports `"continuous"`. The detected language is in the `SpeechData.language` field. To get the language of each final transcript with the `zoom-scribe-multilingual` model in Live mode, set this parameter.

- **`silence_duration_ms`** _(integer)_ (optional) - Default: `350`: Sets the milliseconds of silence that end a turn. Live mode only. To learn more, see [Turn detection](#turn-detection).

- **`diarization`** _(boolean)_ (optional) - Default: `false`: Set to `True` to enable [speaker diarization](#speaker-diarization).

- **`word_time_offsets`** _(boolean)_ (optional) - Default: `false`: Returns word timings in the `SpeechData.words` field. Fast mode only.

- **`channel_separation`** _(boolean)_ (optional) - Default: `false`: Recognizes each channel of stereo audio separately. The channel of each segment is in `metadata["channel_segments"]`. Fast mode only.

- **`vocabulary`** _(list[string])_ (optional) - Default: `None`: Lists words and phrases for Scribe to recognize, such as names and product terms.

- **`text_polishing`** _(boolean)_ (optional) - Default: `false`: Uses Scribe's polished text as the transcript. The recognized text is in `metadata["transcript"]`. Supported for `en-US` only.

- **`extra_kwargs`** _(dict)_ (optional) - Default: `None`: Adds other Scribe request fields. To learn more, see [Additional Scribe fields](#additional-scribe-fields).

### Turn detection

In Live mode, Scribe's own voice activity detection ends each turn after `silence_duration_ms` of silence (350 ms by default, tuned for voice agents). For transcription without an agent, a longer value such as 600 keeps sentences with pauses together and can improve accuracy. To learn more, see [Turn detection](https://docs.livekit.io/agents/logic/turns.md).

### Speaker diarization

You can enable [speaker diarization](https://developers.zoom.us/docs/ai-services/scribe/speech-configuration/) so the STT labels each final transcript with its speaker. When enabled, the STT reports `capabilities.diarization=True`, and each final transcript carries its speaker in one of two ways:

- **One speaker:** the `SpeechData.speaker_id` field holds Scribe's speaker label.
- **Several speakers:** `speaker_id` is empty, and `metadata["speaker_segments"]` lists each speaker's span.

In Fast mode, Scribe labels speakers per request, so the same person can get a different label in each utterance.

```python
session = AgentSession(
    stt=zoom_ai.STT(diarization=True),
    turn_handling={"turn_detection": "stt"},
    # ... llm, tts, etc.
)

```

In Live mode, you can use `MultiSpeakerAdapter` to detect the primary speaker and format the transcripts by speaker. To learn more, see [Primary speaker detection](https://docs.livekit.io/agents/models/stt/diarization.md#multispeakeradapter).

### Additional Scribe fields

The plugin options map to the Scribe API fields of the same name. For a Scribe feature without an option, pass its fields in `extra_kwargs`, in the same shape as the Scribe request. The plugin merges these fields into the request, and they override the matching options:

```python
stt = zoom_ai.STT(
    language_detection="continuous",
    extra_kwargs={"config": {"language_detection": {"candidate_languages": ["en-US", "fr-FR"]}}},
)

```

## Additional resources

The following resources provide more information about using Zoom Scribe with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-zoom-ai/)**: The `livekit-plugins-zoom-ai` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/index.html)**: Reference for the Zoom Scribe STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-zoom-ai)**: View the source or contribute to the LiveKit Zoom Scribe STT plugin.

- **[Zoom Scribe docs](https://developers.zoom.us/docs/ai-services/scribe/)**: Zoom Scribe's full docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Zoom Scribe.

- **[Zoom TTS](https://docs.livekit.io/agents/models/tts/zoom.md)**: Use Zoom TTS for text-to-speech in an `AgentSession`.

- **[Zoom Voice Agent](https://docs.livekit.io/agents/models/realtime/zoom.md)**: Use the Zoom Voice Agent realtime model in an `AgentSession`.

---

This document was rendered at 2026-12-24T14:31:40.879Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/zoom.md](https://docs.livekit.io/agents/models/stt/zoom.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).