LiveKit docs › Build Agents › Models › STT › Fish Audio

---

# Fish Audio STT

> How to use Fish Audio speech-to-text with LiveKit Agents.

## Overview

[Fish Audio](https://fish.audio/) speech-to-text is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Fish Audio plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#stt).

## LiveKit Inference

Available in:
- [ ] Node.js
- [x] Python

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Fish Audio STT without a separate Fish Audio API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Languages | EU endpoint |
| -------- | -------- | --------- | ------ |
| Fish Audio Transcribe Stream 2 | `fishaudio/transcribe-stream-2` | `multi`, `ar`, `as`, `az`, `bn`, `bs`, `cs`, `da`, `de`, `el`, `en`, `es`, `fa`, `fr`, `gu`, `he`, `hi`, `hr`, `hy`, `id`, `it`, `ja`, `jv`, `kk`, `kn`, `ko`, `lv`, `ml`, `mr`, `ms`, `ne`, `nl`, `or`, `pa`, `pl`, `ps`, `pt`, `ro`, `ru`, `sk`, `sr`, `sw`, `ta`, `te`, `th`, `tl`, `tr`, `uk`, `ur`, `uz`, `vi`, `yue`, `zh` |  |

### Usage

To use Fish Audio STT, use the `STT` class from the `inference` module:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="fishaudio/transcribe-stream-2",
        language="en",
        extra_kwargs={
            "keyterms": ["LiveKit", "Fish Audio"],
        },
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

```

### Parameters

The following parameters configure Fish Audio STT in LiveKit Inference:

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) to send to Fish Audio as a language hint. If not set, the model detects the language.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to Fish Audio. For supported fields, see [Model parameters](#model-parameters).

#### Model parameters

LiveKit Inference accepts only the following parameters inside `extra_kwargs`:

| Parameter | Type | Notes |
| --- | --- | --- |
| turn_detection_mode | `"auto" | "vad"` | How Fish Audio ends a turn. With LiveKit Inference, Fish Audio always ends the turn and sends the final transcript. In `"auto"` mode, the default, Fish Audio detects when the user has finished speaking. In `"vad"` mode, Fish Audio ends the turn after `silence_timeout_ms` of silence. |
| eager_eot | `bool` | Whether to emit a preflight transcript when Fish Audio predicts the turn has ended, so [preemptive generation](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation) can start early. Applies only in `"auto"` mode. Defaults to `True`. |
| silence_timeout_ms | `int` | Milliseconds of silence that end a turn. The range is `3000`–`60000` in `"auto"` mode and `300`–`60000` in `"vad"` mode. If unset, Fish Audio uses `5000` in `"auto"` mode and `700` in `"vad"` mode. |
| tag_audio_events | `bool` | Whether to keep sound tags, such as `[laughter]`, in transcripts. Defaults to `False`. |
| keyterms | `list[str]` | Terms to bias recognition toward. Up to 100 terms, each 1–32 characters. LiveKit Inference adds the session's [managed keyterms](https://docs.livekit.io/agents/models/stt/keyterms.md) after your terms and drops any that don't fit. |

### String descriptors

As a shortcut, you can also pass a [model ID](#inference) string directly to the `stt` argument in your `AgentSession`:

```python
from livekit.agents import AgentSession

session = AgentSession(
    stt="fishaudio/transcribe-stream-2:en",
    # ... llm, tts, vad, turn_handling, etc.
)

```

## Plugin

LiveKit's plugin support for Fish Audio lets you connect directly to Fish Audio's [realtime speech recognition API](https://docs.fish.audio/api-reference/endpoint/websocket/asr-realtime) with your own API key. The plugin returns interim and final transcripts with word timings.

Available in:
- [ ] Node.js
- [x] Python

The plugin supports streaming recognition only. Fish Audio detects the language from the speech, so the plugin ignores a language passed to `stream()`.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[fishaudio]~=1.9"

```

### Authentication

The Fish Audio plugin requires a [Fish Audio API key](https://docs.fish.audio/developer-guide/getting-started/api-key). Classic keys include the `stt:write` scope that speech recognition needs. Scoped keys need that scope added.

Set `FISH_API_KEY` in your `.env` file:

```shell
FISH_API_KEY=<your-fish-audio-api-key>

```

### Usage

Use Fish Audio STT in an `AgentSession`. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import fishaudio

session = AgentSession(
    stt=fishaudio.STT(),
    # ... llm, tts, vad, turn_handling, etc.
)

```

### Turn detection

By default, the plugin works with the voice activity detection (VAD) and [turn detector model](https://docs.livekit.io/agents/logic/turns.md#turn-detector-model) configured on the session. When the session ends the user's turn, the plugin tells Fish Audio to commit the transcript for that turn.

To have Fish Audio detect the end of each turn instead, set `turn_detection="stt"`:

```python
from livekit.agents import AgentSession, TurnHandlingOptions
from livekit.plugins import fishaudio

session = AgentSession(
    stt=fishaudio.STT(),
    turn_handling=TurnHandlingOptions(turn_detection="stt"),
    # ... llm, tts, vad, etc.
)

```

The `turn_detection_mode` parameter sets how Fish Audio ends a turn:

| Mode | Behavior |
| --- | --- |
| `"auto"` | Default. Fish Audio detects when the user has finished speaking and ignores other audio, such as background noise or other speakers. If the session ends the turn first, Fish Audio commits the open turn as the user's. |
| `"vad"` | Fish Audio ends the turn after `silence_timeout_ms` of silence. |
| `"manual"` | The session ends the turn through VAD, the turn detector model, or `commit_user_turn()`. If you set `silence_timeout_ms`, Fish Audio also ends the turn after that much silence. Use for push-to-talk, with the session's `turn_detection` set to a value other than `"stt"`. |

In every mode, the plugin sends the agent's recent replies to Fish Audio as context. Fish Audio uses this context to judge whether new speech is a user turn.

In `"auto"` mode, Fish Audio also signals when the turn has probably ended, before it commits the turn. The plugin reports that signal as a preflight transcript, and [preemptive generation](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation) uses it to start the LLM request early. To turn off preflight transcripts, set `eager_eot=False`.

To learn more, see [STT endpointing](https://docs.livekit.io/agents/logic/turns.md#stt-endpointing).

### Keyterms

Use the `keyterms` parameter to bias recognition toward names and terms the model gets wrong:

```python
from livekit.plugins import fishaudio

stt = fishaudio.STT(
    keyterms=["LiveKit", "Fish Audio"],
)

```

The plugin also receives the [managed keyterms](https://docs.livekit.io/agents/models/stt/keyterms.md) for the session and merges them after the terms you pass. Fish Audio accepts terms up to 32 characters long. The plugin drops longer terms, removes duplicates, and keeps the first 100 terms of the merged list.

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/fishaudio/index.html#livekit.plugins.fishaudio.STT).

- **`model`** _("transcribe-stream-1" | "transcribe-stream-2" | str)_ (optional) - Default: `transcribe-stream-2`: Realtime speech recognition model to use.

- **`turn_detection_mode`** _("auto" | "vad" | "manual")_ (optional) - Default: `auto`: Controls how Fish Audio ends a turn. To learn more, see [Turn detection](#turn-detection).

- **`eager_eot`** _(bool)_ (optional) - Default: `True`: Whether to emit a preflight transcript when the turn has probably ended, so preemptive generation can start early.

- **`silence_timeout_ms`** _(int)_ (optional): Milliseconds of silence that end a turn. The valid range and Fish Audio's default depend on the `turn_detection_mode` parameter:

- In `"auto"` mode, the timeout is a fallback for when Fish Audio doesn't end the turn itself. The range is `3000`–`60000`, and the default is `5000`.
- In `"vad"` mode, the timeout is the silence that ends each turn. The range is `300`–`60000`, and the default is `700`.
- In `"manual"` mode, the timeout is a fallback for when the session doesn't end the turn. The range is `300`–`60000`, and the default is `60000`.

- **`interim_results`** _(bool)_ (optional) - Default: `True`: Whether to emit interim transcripts.

- **`tag_audio_events`** _(bool)_ (optional) - Default: `False`: Whether to keep sound tags, such as `[laughter]`, in transcripts.

- **`keyterms`** _(list[str])_ (optional): Terms to bias recognition toward. To learn more, see [Keyterms](#keyterms).

- **`sample_rate`** _(int)_ (optional) - Default: `16000`: Sample rate of the audio sent to Fish Audio, in Hz.

Valid values are: `8000`, `12000`, `16000`, `22050`, `24000`, `32000`, `44100`, and `48000`.

- **`api_key`** _(string)_ (optional) - Environment: `FISH_API_KEY`: Fish Audio API key. Required if the environment variable isn't set.

To change the `eager_eot`, `silence_timeout_ms`, `tag_audio_events`, or `keyterms` parameters during a session, call `update_options()`. Active streams apply the new values without reconnecting. The `eager_eot` parameter applies only in `"auto"` mode.

## Additional resources

The following resources provide more information about using Fish Audio with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-fishaudio/)**: The `livekit-plugins-fishaudio` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/fishaudio/index.html#livekit.plugins.fishaudio.STT)**: Reference for the Fish Audio plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-fishaudio)**: View the source or contribute to the LiveKit Fish Audio plugin.

- **[Fish Audio docs](https://docs.fish.audio/api-reference/endpoint/websocket/asr-realtime)**: Fish Audio's realtime speech recognition API reference.

- **[Fish Audio TTS](https://docs.livekit.io/agents/models/tts/fishaudio.md)**: Use Fish Audio for text-to-speech, through LiveKit Inference or the plugin.

- **[Fish Audio Realtime](https://docs.livekit.io/agents/models/realtime/fishaudio.md)**: Use the Fish Audio Realtime 1 Mini speech-to-speech model in an `AgentSession`.

---

This document was rendered at 2026-12-24T14:31:39.971Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/fishaudio.md](https://docs.livekit.io/agents/models/stt/fishaudio.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).