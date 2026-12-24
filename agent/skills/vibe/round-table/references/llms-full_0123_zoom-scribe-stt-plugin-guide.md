
## Zoom Scribe STT plugin guide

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

##### Capabilities

---

## Keyterm management

Available in:
- [x] Node.js
- [x] Python

## Overview

Keyterms improve recognition of distinctive words such as names, brands, products, places, and technical terms that the STT is most likely to misspell. In specialized domains, getting these few terms right often matters more than general transcription accuracy, and a wrong spelling can break a downstream response or tool call.

LiveKit Agents manages one keyterm set for the session and applies it to whichever STT you use, so you configure keyterms once instead of learning each provider's parameter. This works with models served through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and with STT plugins.

Supply keyterms as static terms you set ahead of time, as terms detected automatically from the live conversation, or both.

## Static keyterms

Pass a list of terms in `stt_context_options` (`keytermsOptions` in Node.js) on the `AgentSession`. These terms are applied for the entire session and are never removed by detection:

**Python**:

```python
from livekit.agents import AgentSession, STTContextOptions, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    stt_context_options=STTContextOptions(
        keyterms=["LiveKit", "Acme Corp"],
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ model: "assemblyai/assemblyai-stt-3-7-realtime-agent" }),
    keytermsOptions: {
        keyterms: ["LiveKit", "Acme Corp"],
    },
    // ... llm, tts, etc.
});

```

Keyterm state is owned by the session, so it survives agent handoffs within the same session.

## Automatic keyterm detection

When you don't know the vocabulary ahead of time, enable automatic detection. A background LLM reads the recent conversation transcript once per user turn (by default) and extracts distinctive spellings, such as a caller's name or a product mentioned during the call. The default detection model runs on [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), so no extra setup is required.

Detection is precision-focused. A wrong keyterm degrades recognition for the rest of the call with no recovery, so a term is applied only after the transcript corroborates it (for example, a spell-out the agent accepts, or the agent's own confident use of the term). Terms that aren't corroborated are tracked as candidates without affecting recognition, and dropped if they're never confirmed. When detection is uncertain, it changes nothing.

Enable automatic detection by setting `enabled` inside `keyterm_detection` (`keytermDetection` in Node.js):

**Python**:

```python
from livekit.agents import AgentSession, STTContextOptions, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    stt_context_options=STTContextOptions(
        keyterms=["LiveKit"],
        keyterm_detection={
            "enabled": True,
            "turn_interval": 1,
        },
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ model: "assemblyai/assemblyai-stt-3-7-realtime-agent" }),
    keytermsOptions: {
        keyterms: ["LiveKit"],
        keytermDetection: {
            enabled: true,
            turnInterval: 1,
        },
    },
    // ... llm, tts, etc.
});

```

Detection requires an STT that supports keyterms. If the STT doesn't, detection doesn't run, and LiveKit Agents logs a warning. See [Supported providers](#providers) for the current list.

### Detection options

Set these keys inside `keyterm_detection`. Node.js uses the camelCase equivalents (for example, `turn_interval` becomes `turnInterval`):

- **`enabled`** _(bool)_ (optional) - Default: `False`: Whether to run the background detector. Static keyterms still apply when detection is off.

- **`llm`** _(LLM | str | None)_ (optional) - Default: `None`: LLM used for extraction. When unset, a built-in detection model (`google/gemma-4-31b-it`) on LiveKit Inference is used. Pass an `LLM` instance or a model string to override. The agent's own LLM isn't used.

- **`turn_interval`** _(int)_ (optional) - Default: `1`: Run a detection pass once per this many user turns. Increase it to run detection less often and reduce LLM calls.

- **`max_keyterms`** _(int | None)_ (optional) - Default: `None`: Cap on the number of confirmed detected keyterms. When the number of confirmed terms exceeds the cap, detection drops the oldest first. Defaults to no cap.

- **`instructions`** _(str | None)_ (optional) - Default: `None`: Override the built-in extraction prompt.

- **`timeout`** _(float)_ (optional) - Default: `10.0`: Maximum time a single detection pass may run before it's dropped, making no change to the keyterms. Python takes seconds (default `10.0`). Node.js takes milliseconds (default `10000`). Raise it if a slow detection `llm` needs longer.

## Read and update keyterms

Read the effective keyterm set, static terms plus any confirmed detected terms, from the session:

**Python**:

```python
print(session.keyterms)

```

---

**Node.js**:

```typescript
console.log(session.keyterms);

```

Replace the static keyterms mid-session with `update_options` (`updateOptions` in Node.js). Auto-detected terms are left in place:

**Python**:

```python
session.update_options(keyterms=["LiveKit", "Acme Corp"])

```

---

**Node.js**:

```typescript
session.updateOptions({ keyterms: ["LiveKit", "Acme Corp"] });

```

## Supported providers

Keyterm management applies to any STT that supports keyterms. LiveKit Agents maps its managed keyterms into each provider's native parameter for you:

| Provider | Native parameter | Available through |
| --- | --- | --- |
| [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md) | `keyterm` | LiveKit Inference, plugin |
| [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) | `keyterms_prompt` | LiveKit Inference, plugin |
| [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md) | `additional_vocab` | LiveKit Inference |

Other keyterm-capable STT plugins also receive the managed set. For example, the Google plugin applies the terms as a recognition boost, when no custom `adaptation` is set. The [Fish Audio plugin](https://docs.livekit.io/agents/models/stt/fishaudio.md#keyterms) merges the managed terms with the terms in its `keyterms` parameter.

For STTs that don't support keyterms, LiveKit Agents ignores the managed terms and logs a warning.

To bypass the managed set on a keyterm-capable provider and pass its native parameter yourself, use `extra_kwargs` (`modelOptions` in Node.js). See the [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md) and [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) pages for per-provider parameters.

## Additional resources

- **[STT models overview](https://docs.livekit.io/agents/models/stt.md)**: Browse all available STT models and providers.

- **[Deepgram STT](https://docs.livekit.io/agents/models/stt/deepgram.md)**: Model parameters and keyterm support for Deepgram.

- **[AssemblyAI STT](https://docs.livekit.io/agents/models/stt/assemblyai.md)**: Model parameters and keyterm support for AssemblyAI.
