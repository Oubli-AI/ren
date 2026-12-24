
## Speechmatics STT

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?stt=speechmatics%2Flinden-1)**: Create a new agent in your browser using speechmatics/linden-1

## Overview

Speechmatics speech-to-text is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Speechmatics plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#stt).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Speechmatics STT without a separate Speechmatics API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | Languages | EU endpoint |
| -------- | -------- | --------- | ------ |
| Speechmatics Linden-1 | `speechmatics/linden-1` | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Oak-1 | `speechmatics/oak-1` | `multi`, `ar`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cs`, `cy`, `da`, `de`, `el`, `en`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Enhanced | `speechmatics/enhanced` **RETIRED** (October 5, 2026; use `speechmatics/linden-1`) | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |
| Speechmatics Standard | `speechmatics/standard` **RETIRED** (October 5, 2026; use `speechmatics/linden-1`) | `ar`, `ar_en`, `ba`, `be`, `bg`, `bn`, `ca`, `cmn`, `cmn_en`, `cmn_en_ms_ta`, `cs`, `cy`, `da`, `de`, `el`, `en`, `en_ms`, `en_ta`, `eo`, `es`, `et`, `eu`, `fa`, `fi`, `fr`, `ga`, `gl`, `he`, `hi`, `hr`, `hu`, `ia`, `id`, `it`, `ja`, `ko`, `lt`, `lv`, `mn`, `mr`, `ms`, `mt`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sk`, `sl`, `sv`, `sw`, `ta`, `th`, `tl`, `tr`, `ug`, `uk`, `ur`, `vi`, `yue` | ✓ |

> ⚠️ **Retired models**
> 
> Retired models are no longer accessible. If you're using a retired model, switch to a currently available model.

### Usage

To use Speechmatics, use the `STT` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="speechmatics/linden-1",
        language="en"
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "speechmatics/linden-1",
        language: "en"
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

```

### Voice activity detection

This section applies to LiveKit Inference. With the [plugin](#plugin), turn detection is set by `turn_detection_mode`, which defaults to `EXTERNAL` and needs a VAD running in your agent. See [Turn detection](#turn-detection).

Used through LiveKit Inference, `speechmatics/linden-1` detects the end of speech server-side, so your agent doesn't need a VAD.

### Oak 1 multilingual medical transcription

Use `speechmatics/oak-1` for multilingual medical speech. Set `language="multi"` or omit the language for automatic detection. A single language, such as `en`, acts as a recognition hint. Final transcripts include the detected language.

Oak requires mono PCM audio at 16 kHz. It doesn't detect the end of a turn from silence. Configure a [VAD](https://docs.livekit.io/agents/logic/turns/vad.md) in your agent so the SDK finalizes each turn. If you manage the WebSocket directly, send `session.finalize` after the audio for each turn; without it, the session produces interim transcripts without a final.

For Oak, the supported `extra_kwargs` fields are `enable_partials`, `language_hints` (a list of supported language codes), and `diarization="none"`. Speaker diarization and custom dictionary are unavailable. Other model parameters in the table below, including `output_locale`, aren't forwarded for Oak.

### Parameters

- **`model`** _(string)_: The model to use for the STT. See [model IDs](#inference) for available models.

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) for the transcription. If not set, the provider default applies.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the Speechmatics STT API. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js). For `speechmatics/oak-1`, use the supported fields in [Oak 1 multilingual medical transcription](#oak-1).

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| domain | `string` |  | Domain-specific language pack for improved accuracy in a vertical, for example `finance`. |
| output_locale | `string` |  | BCP-47 locale that controls output formatting conventions, such as spelling and number formats. Locales are per language, for example `en-GB`, `en-US`, and `en-AU` for English. See [Languages](https://docs.speechmatics.com/speech-to-text/languages). A locale the language doesn't offer fails the session, and the error names the language it was rejected for. |
| max_delay | `float` | `1.0` | Maximum delay in seconds between the end of a spoken word and the final transcript. Valid range `0.7`–`4.0`. Lower values reduce latency but can reduce accuracy. Not supported by `speechmatics/linden-1`. |
| max_delay_mode | `string` |  | How `max_delay` is applied. `flexible` lets the model exceed the delay to finish recognizing entities such as numbers; `fixed` enforces the delay strictly. Not supported by `speechmatics/linden-1`. |
| diarization | `string` | `none` | Speaker diarization mode. `speaker` attributes each transcript segment to a speaker; `none` disables it. These are the only two values `speechmatics/linden-1` accepts, and any other value returns an error. See [Speaker diarization](#speaker-diarization). |
| speaker_sensitivity | `float` |  | Sensitivity of speaker detection, from `0.0` to `1.0`. Higher values help distinguish speakers with similar voices. Applies when `diarization` is set to `speaker`. |
| max_speakers | `int` |  | Maximum number of speakers to detect when diarization is enabled. |
| prefer_current_speaker | `bool` | `false` | When diarization is enabled, reduces the likelihood of switching between similar-sounding speakers. |
| enable_partials | `bool` | `true` | Emit interim transcript results before the final transcript. |
| enable_entities | `bool` |  | Enable entity detection and formatting, such as numbers, dates, and currencies. See the [Speechmatics entities docs](https://docs.speechmatics.com/speech-to-text/formatting#smart-formatting). Entity formatting is always on for `speechmatics/linden-1`, which doesn't support this parameter. |
| punctuation_overrides | `dict` |  | Override default punctuation behavior, such as the set of permitted punctuation marks. |
| additional_vocab | `list[dict]` |  | Custom vocabulary to boost recognition of domain-specific words. Each entry is a dict with a `content` field and optional `sounds_like` pronunciation variants. See [Keyterms](#keyterms). |
| end_of_utterance_silence_trigger | `float` |  | Duration of silence in seconds that triggers the end of an utterance and emits a final transcript. Not supported by `speechmatics/linden-1`. |
| audio_filtering_config | `dict` |  | Advanced audio filtering configuration passed through to Speechmatics, such as a volume threshold. Not supported by `speechmatics/linden-1`. |
| transcript_filtering_config | `dict` |  | Advanced transcript filtering configuration passed through to Speechmatics. Not supported by `speechmatics/linden-1`. |

For more details on these options, see the [Agent STT API reference](https://docs.speechmatics.com/api-ref/agent-stt-websocket) for `speechmatics/linden-1`, or the [real-time API reference](https://docs.speechmatics.com/api-ref/realtime-transcription-websocket) for Oak and the deprecated models. LiveKit Inference supports the Oak fields listed above.

## Plugin

The Speechmatics plugin connects directly to the Speechmatics Agent STT API with your own API key.

Available in:
- [ ] Node.js
- [x] Python

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[speechmatics,silero]~=1.8"

```

### Authentication

The Speechmatics plugin requires an [API key](https://docs.speechmatics.com/get-started/authentication).

Set `SPEECHMATICS_API_KEY` in your `.env` file.

### Endpoint

The plugin connects to `wss://eu2.rt.speechmatics.com/v2/agent` by default. To use a different region or a self-hosted deployment, set the `base_url` parameter:

```python
stt = speechmatics.STT(
    base_url="wss://global.rt.speechmatics.com/v2/agent",
)

```

Speechmatics automatically routes each connection to its nearest regional server through the `global` endpoint. If you have data residency requirements, pin to a region instead:

| Region | Endpoint |
| --- | --- |
| All regions | `wss://global.rt.speechmatics.com/v2/agent` |
| Europe | `wss://eu.rt.speechmatics.com/v2/agent` |
| US | `wss://us.rt.speechmatics.com/v2/agent` |
| Australia | `wss://au.rt.speechmatics.com/v2/agent` |

For the full list, see [Supported endpoints](https://docs.speechmatics.com/get-started/authentication#supported-endpoints).

### Usage

Use Speechmatics STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.plugins import speechmatics

session = AgentSession(
    stt=speechmatics.STT(),
    # ... llm, tts, etc.
)

```

### Turn detection

The `turn_detection_mode` parameter sets which component detects the end of a turn. It supports two modes:

| Mode | Detection method |
| --- | --- |
| `EXTERNAL` (default) | A VAD running in your agent. Speechmatics doesn't detect the end of speech in this mode, so the VAD signals it. Works with LiveKit's [turn detection](https://docs.livekit.io/agents/logic/turns.md). |
| `VAD` | Speechmatics' own server-side voice activity detection. |

The default `EXTERNAL` mode needs no extra configuration, as shown in the [Usage](#plugin-usage) example.

> ℹ️ **Silero VAD in EXTERNAL mode**
> 
> In `EXTERNAL` mode, the plugin loads Silero VAD automatically when you don't pass a `vad` parameter. To use a different VAD, pass it as `vad`. To provide the end-of-turn signal yourself, pass `vad=None` and call `finalize()` from your own logic.

To have Speechmatics detect the end of a turn instead, set `turn_detection_mode` to `VAD`, and set `turn_detection="stt"` in the turn handling options. Without `turn_detection="stt"`, the session ignores the end-of-speech events the plugin emits:

```python
from livekit.agents import AgentSession, TurnHandlingOptions
from livekit.plugins import speechmatics

session = AgentSession(
    stt=speechmatics.STT(
        turn_detection_mode=speechmatics.TurnDetectionMode.VAD,
    ),
    turn_handling=TurnHandlingOptions(
        turn_detection="stt",
    ),
    # ... llm, tts, etc.
)

```

### Parameters

This section describes the key parameters for the Speechmatics STT plugin. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/speechmatics/index.html#livekit.plugins.speechmatics.STT) for a complete list of all available parameters.

- **`api_key`** _(string)_ (optional): Speechmatics API key. Defaults to the `SPEECHMATICS_API_KEY` environment variable. See [Authentication](#authentication).

- **`base_url`** _(string)_ (optional) - Default: `wss://eu2.rt.speechmatics.com/v2/agent`: The Speechmatics endpoint to connect to. See [Endpoint](#endpoint).

- **`model`** _(Model | string)_ (optional) - Default: `linden-1`: The transcription model. `linden-1` is currently the only model the Speechmatics Agent STT API accepts. A name it doesn't accept falls back to `linden-1` with a warning, rather than failing the session.

- **`language`** _(LanguageCode)_ (optional) - Default: `en`: [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) for the input audio. All languages are global, meaning that regardless of which language you select, the system can recognize different dialects and accents. For the full list, see [Supported Languages](https://docs.speechmatics.com/speech-to-text/languages).

- **`include_partials`** _(bool)_ (optional) - Default: `false`: Include partial transcript segments in the output. Partial transcript segments arrive as `AddPartialSegment` messages and allow you to receive preliminary results that update as more context is available, until the higher-accuracy final transcript segment arrives as an `AddSegment` message. Partial transcript segments are returned faster but without any post-processing such as formatting. When enabled, the STT service emits `INTERIM_TRANSCRIPT` events.

- **`enable_diarization`** _(bool)_ (optional) - Default: `true`: Enable speaker diarization. When enabled, each transcript segment is attributed to a speaker. You can use the `speaker_sensitivity` parameter to adjust the sensitivity of diarization. To learn more, see [Speaker diarization](#speaker-diarization).

- **`turn_detection_mode`** _(TurnDetectionMode)_ (optional) - Default: `TurnDetectionMode.EXTERNAL`: Sets which component detects the end of a turn. See [Turn detection](#turn-detection) for the available modes and examples.

- **`vad`** _(VAD)_ (optional): Voice activity detector that signals the end of a turn. This parameter applies only to `EXTERNAL` turn detection mode. It's ignored in `VAD` mode, where Speechmatics closes turns itself.

In `EXTERNAL` mode, the plugin loads [Silero VAD](https://docs.livekit.io/agents/logic/turns/vad.md) automatically when this parameter isn't set. Pass `vad=None` to opt out and call `finalize()` from your own logic. See [Turn detection](#turn-detection).

- **`speaker_format`** _(string)_ (optional): Formatter for speaker identification in transcription output. The following attributes are available:

- `{speaker_id}`: The ID of the speaker.
- `{text}`: The text spoken by the speaker.
By default, if speaker diarization is enabled and this parameter is not set, the transcription output is _not_ formatted for speaker identification.

The system instructions for the language model might need to include any necessary instructions to handle the formatting. To learn more, see [Speaker diarization](#speaker-diarization).

- **`speaker_sensitivity`** _(float)_ (optional) - Default: `0.5`: Sensitivity of speaker detection. Valid values are between `0` and `1`. Higher values increase sensitivity and can help when two or more speakers have similar voices. To learn more, see [Speaker sensitivity](https://docs.speechmatics.com/speech-to-text/features/diarization#speaker-sensitivity).

This parameter applies only when `enable_diarization` is `True`, which is the default.

- **`prefer_current_speaker`** _(bool)_ (optional) - Default: `false`: When speaker diarization is enabled and this is set to `True`, it reduces the likelihood of switching between similar sounding speakers. To learn more, see [Prefer current speaker](https://docs.speechmatics.com/speech-to-text/features/diarization#prefer-current-speaker).

- **`max_speakers`** _(int)_ (optional): The maximum number of speakers to detect in the session. Valid values are between `2` and `100`. If not set, the number of speakers is unrestricted.

This parameter applies only when `enable_diarization` is `True`, which is the default.

- **`known_speakers`** _(list[SpeakerIdentifier])_ (optional): Speakers identified in an earlier session, so the same labels are applied to them again. Retrieve them from a running session with `get_speaker_ids()`. To learn more, see [Reusing speaker labels across sessions](#reusing-speaker-labels-across-sessions).

This parameter applies only when `enable_diarization` is `True`, which is the default.

- **`additional_vocab`** _(list[AdditionalVocabEntry])_ (optional): Custom vocabulary that biases recognition towards domain-specific words. Each entry has a `content` field and optional `sounds_like` pronunciation variants. See [Keyterms](#keyterms).

- **`domain`** _(string)_ (optional): Domain-specific language pack for improved accuracy in a vertical, for example `finance`.

- **`output_locale`** _(string)_ (optional): BCP-47 locale that controls output formatting conventions, such as spelling and number formats. For example, `en-GB`.

## Keyterms

Speechmatics supports keyterms through the `additional_vocab` parameter on `speechmatics/linden-1` and the deprecated Enhanced and Standard models. Oak doesn't support keyterms. Speechmatics calls this feature the [custom dictionary](https://docs.speechmatics.com/speech-to-text/features/custom-dictionary). You can only set keyterms when the session starts. Speechmatics doesn't accept changes to `additional_vocab` mid-session.

With the plugin, pass it to the `STT` constructor. Each entry takes a `content` value and optional `sounds_like` pronunciation variants, for when the spelling doesn't match how the word is said:

```python
from livekit.plugins import speechmatics
from livekit.plugins.speechmatics import AdditionalVocabEntry

stt = speechmatics.STT(
    additional_vocab=[
        AdditionalVocabEntry(content="Speechmatics"),
        AdditionalVocabEntry(content="LiveKit", sounds_like=["live kit"]),
    ],
)

```

With [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), pass the same entries as plain dicts inside `extra_kwargs`:

```python
from livekit.agents import inference

stt = inference.STT(
    model="speechmatics/linden-1",
    extra_kwargs={
        "additional_vocab": [
            {"content": "Speechmatics"},
            {"content": "LiveKit", "sounds_like": ["live kit"]},
        ],
    },
)

```

To manage keyterms across providers, or detect them automatically from the conversation, see [Keyterm management](https://docs.livekit.io/agents/models/stt/keyterms.md).

## Speaker diarization

Speaker diarization attributes speech to individual speakers. When enabled, the STT reports `capabilities.diarization = True`, and the transcription output can include speaker information through the `speaker_id` and `text` attributes.

Agent STT labels one speaker per transcript segment, not per word. A segment is the unit the service emits: `AddSegment` for a final transcript and `AddPartialSegment` for an interim one. Each segment has at most one speaker, so overlapping speech from two people is never labeled within the same segment. The plugin surfaces each segment as a LiveKit transcript event, which means the speaker label changes between events, never inside one.

Speakers are labeled in the order they are first heard: `S1`, `S2`, and so on. Labels hold for the session but aren't stable across sessions unless you carry them over with `known_speakers`.

With diarization enabled, wrap the Speechmatics STT with [`MultiSpeakerAdapter`](https://docs.livekit.io/agents/models/stt/diarization.md#multispeakeradapter) to detect the primary speaker and format transcripts by speaker.

Enable diarization in the `STT` constructor. LiveKit Inference uses a string `diarization` mode, while the plugin uses the boolean `enable_diarization`:

**LiveKit Inference**:

```python
stt = inference.STT(
    model="speechmatics/linden-1",
    extra_kwargs={
        # "none" or "speaker"
        "diarization": "speaker",
    },
)

```

---

**Plugin**:

```python
stt = speechmatics.STT(
    enable_diarization=True,
    speaker_format="<{speaker_id}>{text}</{speaker_id}>",
)

```

With the plugin, use `speaker_format` to format speaker output. For example:

- `<{speaker_id}>{text}</{speaker_id}>` produces `<S1>Hello</S1>`.
- `[Speaker {speaker_id}] {text}` produces `[Speaker S1] Hello`.

Segments the service can't attribute to a speaker are labeled `UU`, so a format string renders them as `<UU>Hello</UU>`. With diarization disabled, every segment is labeled `UU`.

Include the format in your agent instructions so the language model reads the labels as speaker attribution rather than as part of what was said. Two settings help when speakers are hard to separate: raise `speaker_sensitivity` to split similar-sounding voices more aggressively, and set `prefer_current_speaker` to reduce switching mid-turn. To learn more, see [Speaker diarization](https://docs.speechmatics.com/speech-to-text/features/diarization).

### Reusing speaker labels across sessions

Speaker labels are assigned per session, so the same person is usually `S1` in one session and something else in the next. To keep labels stable, call `get_speaker_ids()` on the STT once each speaker has said at least five words, then pass the result as `known_speakers` when you create the STT for the next session:

```python
speakers = await stt.get_speaker_ids()

# ... later, in a new session
stt = speechmatics.STT(
    enable_diarization=True,
    known_speakers=speakers,
)

```

`get_speaker_ids()` returns the speakers for the STT's open stream. If the STT has more than one stream open, it returns a list of results, one per stream.

## Additional resources

The following resources provide more information about using Speechmatics with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-speechmatics/)**: The `livekit-plugins-speechmatics` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/speechmatics/index.html#livekit.plugins.speechmatics.STT)**: Reference for the Speechmatics STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-speechmatics)**: View the source or contribute to the LiveKit Speechmatics STT plugin.

- **[Speechmatics plugin guide](https://docs.speechmatics.com/integrations-and-sdks/livekit/stt)**: Speechmatics' own guide to this plugin.

- **[Agent STT API reference](https://docs.speechmatics.com/api-ref/agent-stt-websocket)**: The WebSocket API the plugin speaks.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Speechmatics STT.

---

##### Additional models

---

## Amazon Transcribe plugin guide

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [Amazon Transcribe](https://docs.aws.amazon.com/transcribe/latest/dg/what-is.html) as an STT provider for your voice agents.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[aws]~=1.8"

```

### Authentication

The Amazon Transcribe plugin requires an [AWS API key](https://docs.aws.amazon.com/general/latest/gr/aws-sec-cred-types.html).

Set the following environment variables in your `.env` file:

```shell
AWS_ACCESS_KEY_ID=<aws-access-key-id>
AWS_SECRET_ACCESS_KEY=<aws-secret-access-key>
AWS_DEFAULT_REGION=<aws-deployment-region>

```

### Usage

Use Amazon Transcribe STT in an `AgentSession` or as a standalone transcription service. For example, you can use this STT in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.plugins import aws

session = AgentSession(
   stt = aws.STT(
      session_id="my-session-id",
      language="en-US",
      vocabulary_name="my-vocabulary",
      vocab_filter_name="my-vocab-filter",
      vocab_filter_method="mask",
   ),
   # ... llm, tts, etc.
)

```

### Multilingual

For multilingual scenarios, the plugin can auto-detect the language at the start of the stream or detect switches between languages mid-stream. Pick the simplest mode that fits your use case. Auto-detection is more flexible than a fixed language but less reliable, especially with short utterances or specialized vocabulary.

#### Single-language auto-detection

Detects the language once at the start of the session and uses it for all transcripts. Use this when the language is unknown at the start of the session but stable for its duration. Provide between 2 and 12 candidate language codes:

```python
from livekit.plugins import aws

session = AgentSession(
   stt = aws.STT(
      identify_language=True,
      language_options="en-US,es-US,fr-FR",
   ),
   # ... llm, tts, etc.
)

```

#### Mid-stream language switching

Detects language switches per segment of speech. Use this when speakers may switch languages mid-conversation, like multilingual customer support. Each final transcript reports the detected language:

```python
from livekit.plugins import aws

session = AgentSession(
   stt = aws.STT(
      identify_multiple_languages=True,
      language_options="en-US,es-US,fr-FR,de-DE,ja-JP,ko-KR,zh-HK,pt-BR,hi-IN,vi-VN,pl-PL,ru-RU",
   ),
   # ... llm, tts, etc.
)

```

#### Multilingual turn detection

Pairs mid-stream switching with the [multimodal turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-turn-detector) so end-of-turn predictions adapt to the language of each segment.

```python
from livekit.agents import inference
from livekit.plugins import aws

session = AgentSession(
   stt = aws.STT(
      identify_multiple_languages=True,
      language_options="en-US,es-US,fr-FR",
   ),
   turn_detection=inference.TurnDetector(),
   # ... llm, tts, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/aws/index.html#livekit.plugins.aws.STT) for a complete list of all available parameters.

- **`speech_region`** _(string)_ (optional) - Default: `us-east-1` - Environment: `AWS_DEFAULT_REGION`: The region of the AWS deployment. Required if the environment variable isn't set.

- **`language`** _(LanguageCode)_ (optional) - Default: `en-US`: [Language code](https://docs.livekit.io/agents/models/stt.md#language-codes) for the audio. Ignored when `identify_language` or `identify_multiple_languages` is enabled. For a full list of supported languages, see the [Supported languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html) page.

- **`identify_language`** _(bool)_ (optional) - Default: `False`: Enable automatic detection of a single dominant language for the stream. Provide candidate languages with `language_options`. Cannot be combined with `identify_multiple_languages`.

- **`identify_multiple_languages`** _(bool)_ (optional) - Default: `False`: Detect language switches mid-stream so the agent can transcribe each segment in the spoken language. Provide candidate languages with `language_options`. Cannot be combined with `identify_language`.

- **`language_options`** _(string)_ (optional): Comma-separated list of expected [language codes](https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html) (between 2 and 12 codes). Required when `identify_language` or `identify_multiple_languages` is enabled.

- **`preferred_language`** _(string)_ (optional): A language code from `language_options` that biases detection toward this language. Only applies when `identify_language` or `identify_multiple_languages` is enabled.

- **`vocabulary_names`** _(string)_ (optional): Comma-separated list of per-language custom vocabulary names that map to the codes in `language_options`. Use when different candidate languages have different vocabularies. Only applies when `identify_language` or `identify_multiple_languages` is enabled.

- **`vocabulary_filter_names`** _(string)_ (optional): Comma-separated list of per-language custom vocabulary filter names that map to the codes in `language_options`. Only applies when `identify_language` or `identify_multiple_languages` is enabled.

- **`vocabulary_name`** _(string)_ (optional) - Default: `None`: Name of the custom vocabulary you want to use when processing your transcription. To learn more, see [Custom vocabularies](https://docs.aws.amazon.com/transcribe/latest/dg/custom-vocabulary.html).

- **`session_id`** _(string)_ (optional): Name for your transcription session. If left empty, Amazon Transcribe generates an ID and returns it in the response.

- **`vocab_filter_name`** _(string)_ (optional) - Default: `None`: Name of the custom vocabulary filter that you want to use when processing your transcription. To learn more, see [Using custom vocabulary filters to delete, mask, or flag words](https://docs.aws.amazon.com/transcribe/latest/dg/vocabulary-filtering.html).

- **`vocab_filter_method`** _(string)_ (optional) - Default: `None`: Display method for the vocabulary filter. To learn more, see [Using custom vocabulary filters to delete, mask, or flag words](https://docs.aws.amazon.com/transcribe/latest/dg/vocabulary-filtering.html).

## Additional resources

The following resources provide more information about using Amazon Transcribe with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-aws/)**: The `livekit-plugins-aws` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/aws/index.html#livekit.plugins.aws.STT)**: Reference for the Amazon Transcribe STT plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-aws)**: View the source or contribute to the LiveKit Amazon Transcribe STT plugin.

- **[AWS docs](https://docs.aws.amazon.com/transcribe/latest/dg/what-is.html)**: Amazon Transcribe's full docs site.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Amazon Transcribe.
