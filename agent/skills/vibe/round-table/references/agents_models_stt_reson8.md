LiveKit docs › Build Agents › Models › STT › Additional models › Reson8

---

# Reson8 STT plugin guide

> How to use the Reson8 STT plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Reson8](https://reson8.dev) as an STT provider for your voice agents. Because Reson8 detects conversational turn boundaries on its servers, your agent can use the STT stream to decide when the user has finished speaking.

### Installation

Install the plugin:

```shell
uv add "livekit-agents[reson8]~=1.9"

```

### Authentication

The Reson8 plugin requires a Reson8 API key. You can create one in the [Reson8 console](https://console.reson8.dev).

Set `RESON8_API_KEY` in your `.env` file:

```shell
RESON8_API_KEY=<your-reson8-api-key>

```

### Usage

Use Reson8 STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

To let Reson8 decide when the user's turn ends, set the `turn_detection` key in `turn_handling` to `"stt"`:

```python
from livekit.agents import AgentSession
from livekit.plugins import reson8

session = AgentSession(
    stt=reson8.STT(model="rumble-2"),
    turn_handling={"turn_detection": "stt"},
    # ... llm, tts, etc.
)

```

### Turn detection

While the user speaks, Reson8 estimates the probability that the turn is over. The plugin converts these estimates into transcript events for the agent:

1. When the probability reaches the eager threshold (`eager_probability`), Reson8 sends a turn-end candidate. The plugin emits it as a preflight transcript, a provisional transcript that the agent can act on before the turn ends.
2. If the user keeps speaking, a later candidate replaces the earlier one.
3. When the probability reaches the final threshold (`final_probability`), Reson8 ends the turn. The plugin emits the latest candidate as the final transcript.

The plugin doesn't emit interim transcripts.

With [preemptive generation](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation), the agent starts generating a reply from the preflight transcript before the turn ends. Preemptive generation is on by default.

Tune both thresholds with `TurnOptions`. Each value is a probability between 0 and 1. A lower `eager_probability` value starts preemptive generation sooner, at the cost of more discarded LLM calls. A lower `final_probability` value ends turns sooner, but makes it more likely that the agent replies while the user is only pausing.

For example, to wait longer before ending a turn on `rumble-2`, raise `final_probability` past its default:

```python
stt = reson8.STT(
    model="rumble-2",
    turn=reson8.TurnOptions(eager_probability=0.3, final_probability=0.6),
)

```

Keep the `eager_probability` value below the `final_probability` value. When you set both, the plugin raises a `ValueError` if `eager_probability` is higher. If the two are equal, preemptive generation gets no lead time. When you leave a threshold unset, Reson8 uses the default for the model, so compare a single threshold you set against the default for the other:

| Model | `eager_probability` | `final_probability` |
| --- | --- | --- |
| `rumble-2` | `0.3` | `0.5` |
| `resonant-1` | `0.5` | `0.92` |

Each model has different default thresholds, so values you tune for one model don't transfer to another. When you switch models, start from the defaults for the new model.

To commit the current turn immediately on a stream you create with `stt.stream()`, call `flush()` on the stream.

To learn more, see the following resources:

- [STT endpointing](https://docs.livekit.io/agents/logic/turns.md#stt-endpointing) for how STT-based turn detection works in LiveKit Agents.
- [Turn-taking tuning](https://docs.livekit.io/agents/logic/turns/tuning.md) for endpointing, interruption, and preemptive generation options.
- [Turns](https://docs.reson8.dev/speech-to-text/turns/) in the Reson8 docs.

### Batch transcription

The plugin also transcribes prerecorded audio. Call the `recognize()` method with an audio buffer to get the full transcript in one response:

```python
stt = reson8.STT(model="rumble-2")
event = await stt.recognize(audio_buffer)
print(event.alternatives[0].text)

```

Batch transcription doesn't use turn detection, so the `turn` options apply only to streaming. The plugin reads the sample rate and channel count from the audio buffer instead of `AudioOptions`.

### Languages

Leave the `language` parameter unset to have Reson8 detect the spoken language. To restrict recognition, pass a language code, a comma-separated string, or a list:

```python
reson8.STT(model="rumble-2", language="en")
reson8.STT(model="rumble-2", language="nl,de")
reson8.STT(model="rumble-2", language=["nl", "de"])

```

The plugin checks each code against the languages the model supports and raises a `ValueError` before it sends a request. When you leave `model` unset, the plugin checks against `resonant-1`. The `rumble-2` model supports the codes in `reson8.SUPPORTED_LANGUAGES`. The `resonant-1` model supports `de`, `en`, `es`, `fr`, `fy`, `it`, `nl`, `pl`, `pt`, and `sv`. To learn more, see [Languages](https://docs.reson8.dev/speech-to-text/features/languages/) in the Reson8 docs.

### Vocabulary biasing

Use the `BiasingOptions` class to bias recognition toward names and terms that the model doesn't recognize correctly. Use phrases for a short list of terms, a custom model for a larger vocabulary that you reuse across requests, or patterns for short structured tokens such as order codes:

```python
stt = reson8.STT(
    model="rumble-2",
    biasing=reson8.BiasingOptions(phrases=["LiveKit", "Reson8"]),
)

```

The `BiasingOptions` class accepts the following fields:

| Field | Default | Description |
| --- | --- | --- |
| `phrases` | `None` | Terms to bias recognition toward, up to 250 entries. Pass a list of strings. |
| `custom_model_id` | `None` | ID of a custom model you create in Reson8. |
| `strength` | Reson8 default (`0.45`) | Biasing strength, a non-negative number. With the `rumble-2` model, a value greater than `1` raises a `ValueError`. |
| `patterns` | `None` | Patterns for short alphanumeric tokens, such as `"AMZ[0-9]{6}"`. Setting this with the `rumble-2` model raises a `ValueError`. |

Biasing can lower accuracy on audio that doesn't contain the biased terms. Raise the `strength` value only when the model misses terms you expect. To learn more, see [Custom models](https://docs.reson8.dev/speech-to-text/features/custom-models/) in the Reson8 docs.

### Audio and transcript options

Use `AudioOptions` to describe the audio you stream to Reson8. The plugin changes the sample rate of streaming input to match `sample_rate` but doesn't change the channel count. If the channel count of a frame doesn't match the `num_channels` value, the plugin raises a `ValueError`.

The `AudioOptions` class accepts the following fields:

| Field | Default | Description |
| --- | --- | --- |
| `sample_rate` | `16000` | Sample rate in Hz. |
| `num_channels` | `1` | Channel count of the audio frames, from 1 to 10. |

Use `TranscriptOptions` to choose the detail Reson8 includes with each transcript:

| Field | Default | Description |
| --- | --- | --- |
| `words` | `False` | Include word-level results with timing. |
| `language` | `True` | Include the detected language code. |
| `confidence` | `False` | Include per-word confidence. Applies to the `recognize()` method only. |
| `filler_mode` | Reson8 default (`"natural"`) | Controls how Reson8 handles filler words. The `"clean"` mode removes them, `"natural"` lets the model decide, and `"verbatim"` keeps them. |

For example, to include word timing:

```python
stt = reson8.STT(
    model="rumble-2",
    transcript=reson8.TranscriptOptions(words=True),
)

```

### Updating options

Change the `language`, `turn`, `transcript`, and `biasing` options at runtime with the `update_options()` method. You can't change the `model` and `audio` options after you create the STT instance.

```python
stt.update_options(language="de")

```

An active stream reconnects to apply new options, because Reson8 reads its configuration only when a stream connects. Reson8 keeps turn state on its servers, so the reconnect drops the audio already sent for the turn in progress. Update options between turns to avoid losing user speech.

### Parameters

This section describes some of the available parameters. For a complete list, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/reson8/index.html#livekit.plugins.reson8.STT).

- **`model`** _("resonant-1" | "rumble-2" | string)_ (optional) - Default: `resonant-1`: Reson8 model to use. Set `"rumble-2"` to use the latest Reson8 model.

- **`language`** _(string | list[string])_ (optional): One or more language codes to restrict recognition to. When unset, Reson8 detects the language. To learn more, see [Languages](#languages).

- **`turn`** _(TurnOptions)_ (optional): Turn detection thresholds. When unset, Reson8 uses the defaults for the model. To learn more, see [Turn detection](#turn-detection).

- **`audio`** _(AudioOptions)_ (optional): Sample rate and channel count of the audio streamed to Reson8. To learn more, see [Audio and transcript options](#audio-and-transcript-options).

- **`transcript`** _(TranscriptOptions)_ (optional): Detail to include with transcripts. To learn more, see [Audio and transcript options](#audio-and-transcript-options).

- **`biasing`** _(BiasingOptions)_ (optional): Vocabulary biasing options. To learn more, see [Vocabulary biasing](#vocabulary-biasing).

- **`api_key`** _(string)_ (optional) - Default: `env:RESON8_API_KEY`: Reson8 API key. Defaults to the `RESON8_API_KEY` environment variable.

- **`base_url`** _(string)_ (optional) - Default: `https://api.reson8.dev`: Base URL of the Reson8 API. Set it to use a self-hosted Reson8 deployment. Defaults to the `RESON8_BASE_URL` environment variable, then `https://api.reson8.dev`.

## Additional resources

The following resources provide more information about using Reson8 with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-reson8/)**: The `livekit-plugins-reson8` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/reson8/index.html#livekit.plugins.reson8.STT)**: Reference for the Reson8 STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-reson8)**: View the source or contribute to the LiveKit Reson8 STT plugin.

- **[Reson8 docs](https://docs.reson8.dev/)**: Reson8's speech-to-text documentation.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Reson8.

---

This document was rendered at 2026-12-24T14:31:40.537Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/reson8.md](https://docs.livekit.io/agents/models/stt/reson8.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).