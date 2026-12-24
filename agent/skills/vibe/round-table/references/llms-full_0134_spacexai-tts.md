
## SpaceXAI TTS

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?tts=xai%2Ftts-1)**: Create a new agent in your browser using xai/tts-1

## Overview

SpaceXAI TTS is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [SpaceXAI plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#tts).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access SpaceXAI TTS without a separate SpaceXAI API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model ID | Languages | EU endpoint |
| -------- | --------- | ------ |
| `xai/tts-1` | `auto`, `en`, `ar-EG`, `ar-SA`, `ar-AE`, `bn`, `zh`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `pt-BR`, `pt-PT`, `ru`, `es-MX`, `es-ES`, `tr`, `vi` | ✓ |

### Usage

To use SpaceXAI, use the `TTS` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="xai/tts-1", 
        voice="ara", 
        language="en"
    ),
    # ... stt, llm, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';
const session = new AgentSession({
    tts: new inference.TTS({
        model: "xai/tts-1",
        voice: "ara",
    }),
    // ... stt, llm, vad, turnHandling, etc.
});

```

### Parameters

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`voice`** _(string)_: The voice ID used for speech generation. For guidance on selecting a voice, see [voices](#voices).

- **`language`** _(string)_ (optional): Language code for the input text. If not set, the model default applies.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the SpaceXAI TTS API. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

- **`fallback`** _(string | dict | list)_ (optional): One or more backup models that LiveKit Inference tries, in order, if this model fails. Each entry is a `"provider/model:voice"` string or an object with `model`, `voice`, and optional `extra_kwargs` fields. To learn more, see [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference).

In Node.js the `extra_kwargs` field is called `extraKwargs`.

LiveKit Inference tries [default fallback models](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models) last unless you [opt out](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models-opt-out).

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| speed | `float` | `1.0` | Speaking rate, where `1.0` is normal. Values below `1.0` slow speech down and values above `1.0` speed it up. |

### Voices

The following is a sample of the SpaceXAI voices available in LiveKit Inference. For a complete list of voices, see the [SpaceXAI TTS documentation](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech).

| Provider | Name | Description | Language | ID |
| -------- | ---- | ----------- | -------- | -------- |
| xAI | Ara | Warm, friendly | `en-US` | `xai/tts-1:ara` |
| xAI | Eve | Energetic, upbeat | `en-US` | `xai/tts-1:eve` |
| xAI | Leo | Authoritative, strong | `en-US` | `xai/tts-1:leo` |
| xAI | Rex | Confident, clear | `en-US` | `xai/tts-1:rex` |
| xAI | Sal | Smooth, balanced | `en-US` | `xai/tts-1:sal` |
| xAI | Carina | Soft, empathetic | `en-US` | `xai/tts-1:carina` |
| xAI | Zagan | Powerful, dramatic | `en-US` | `xai/tts-1:zagan` |
| xAI | Helix | Bold, dynamic | `en-US` | `xai/tts-1:helix` |
| xAI | Orion | Rich, cinematic | `en-US` | `xai/tts-1:orion` |
| xAI | Luna | Gentle, patient | `en-US` | `xai/tts-1:luna` |
| xAI | Iris | Friendly, upbeat | `en-US` | `xai/tts-1:iris` |
| xAI | Altair | Elegant, refined | `en-US` | `xai/tts-1:altair` |
| xAI | Zenith | Sharp, focused | `en-US` | `xai/tts-1:zenith` |
| xAI | Perseus | Strong, confident | `en-US` | `xai/tts-1:perseus` |
| xAI | Helios | Upbeat, energetic | `en-US` | `xai/tts-1:helios` |
| xAI | Lux | Grounded, calm | `en-US` | `xai/tts-1:lux` |
| xAI | Kepler | Inventive, forward-thinking | `en-US` | `xai/tts-1:kepler` |
| xAI | Rigel | Precise, professional | `en-US` | `xai/tts-1:rigel` |
| xAI | Cosmo | Bright, curious | `en-US` | `xai/tts-1:cosmo` |
| xAI | Celeste | Compassionate, confident | `en-US` | `xai/tts-1:celeste` |
| xAI | Ursa | Friendly, warm | `en-US` | `xai/tts-1:ursa` |
| xAI | Sirius | Quick-witted, clever | `en-US` | `xai/tts-1:sirius` |
| xAI | Lumen | Warm, articulate | `en-US` | `xai/tts-1:lumen` |
| xAI | Castor | Charismatic, down-to-earth | `en-US` | `xai/tts-1:castor` |
| xAI | Naksh | Warm, thoughtful | `en-US` | `xai/tts-1:naksh` |
| xAI | Atlas | Confident, commanding | `en-US` | `xai/tts-1:atlas` |

### String descriptors

As a shortcut, you can also pass a descriptor with the [model ID](#inference) and voice directly to the `tts` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    tts="xai/tts-1:ara",
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "xai/tts-1:ara",
    // ... llm, stt, vad, turnHandling, etc.
});

```

## Plugin

Use the SpaceXAI plugin to connect directly to SpaceXAI's TTS API with your own API key. For Node.js, use [LiveKit Inference](#inference) instead.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[xai]~=1.8"

```

### Authentication

The SpaceXAI plugin requires a [SpaceXAI API key](https://console.x.ai/).

Set `XAI_API_KEY` in your `.env` file.

### Usage

Use SpaceXAI TTS in an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import xai

session = AgentSession(
  tts = xai.TTS(
    voice="ara",
  ),
  # ... llm, stt, etc.
)

```

### Parameters

This section describes some of the available parameters. See the plugin reference links in the [Additional resources](#additional-resources) section for a complete list of all available parameters.

- **`voice`** _(GrokVoices | string)_ (optional) - Default: `ara`: The voice ID used for speech generation.

- **`optimize_streaming_latency`** _(int)_ (optional): Latency optimization level for streaming synthesis. `0`: No optimization, best audio quality. `1`: Lower time-to-first-audio with minor quality tradeoff. `2`: Lowest time-to-first-audio with more noticeable quality tradeoff.

- **`speed`** _(float)_ (optional): Speaking-rate multiplier for generated audio, where `1.0` is normal speed. Values below `1.0` slow down speech, values above `1.0` speed it up. Range: `0.7` to `1.5`.

- **`text_normalization`** _(bool)_ (optional): Whether to normalize written-form text such as numbers, abbreviations, and symbols into spoken form before synthesis.

## Speech tags

SpaceXAI TTS supports speech tags that add expressive delivery to synthesized speech. There are two categories of tags:

- **Inline tags** insert a vocal expression at a specific point in the text. For example, a `[pause]` tag can create a short pause, while a `[laugh]` tag can add laughter.
- **Wrapping tags** modify how a section of text is delivered. For example, `<whisper>a secret</whisper>` delivers the text in a whispered voice, while `<slow>text</slow>` is spoken at a slower pace.

Tags can be combined for layered effects:

```markdown
So I walked in and [pause] there it was. [laugh]

I need to tell you something. <whisper>It is a secret.</whisper>

<slow><soft>Goodnight, sleep well.</soft></slow>

```

For a complete list of tags and examples, see the [SpaceXAI speech tags documentation](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech#speech-tags).

## Expressive mode

SpaceXAI TTS works with [expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md). Set `expressive=True` on your `AgentSession` and the LLM adds the [speech tags](#speech-tags) above automatically, shaping delivery through prosody, non-verbal sounds, and pauses. To adjust the delivery, see [Customization](https://docs.livekit.io/agents/models/tts/expressive.md#customization).

SpaceXAI's expressive delivery comes from prosody, non-verbal sounds, and pauses rather than a mood label, so it doesn't publish an `lk.expression` mood. Its speech is expressive, but it can't drive the [mood UI](https://docs.livekit.io/agents/models/tts/expressive.md#expression-attribute). For prompting techniques you can apply by hand, see [Voice realism](https://docs.livekit.io/agents/start/prompting.md#voice-realism).

## Additional resources

The following resources provide more information about using SpaceXAI with LiveKit Agents.

- **[Expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md)**: Let the LLM shape SpaceXAI delivery with prosody, sounds, and pauses automatically.

- **[SpaceXAI docs](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech)**: SpaceXAI TTS docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and SpaceXAI TTS.

- **[Prompting voice agents to sound more realistic](https://livekit.com/blog/prompting-voice-agents-to-sound-more-realistic)**: Tips for using emotion tagging and prompt design to make voice agents sound natural.

---

##### Additional models

---

## AsyncAI TTS plugin guide

Available in:
- [ ] Node.js
- [x] Python

## Overview

This plugin allows you to use [AsyncAI](https://async.com/ai-voices) as a TTS provider for your voice agents.

### Installation

Install the plugin from PyPI:

**Python**:

```shell
uv add "livekit-agents[asyncai]~=1.8"

```

### Authentication

The AsyncAI plugin requires an [AsyncAI API key](https://docs.async.com/getting-started-with-the-async-voice-api-990331m0#get-your-api-key).

Set `ASYNCAI_API_KEY` in your `.env` file.

### Usage

Use AsyncAI TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import asyncai

session = AgentSession(
   tts=asyncai.TTS(
      model="async_flash_v1.0",
   )
   # ... llm, stt, etc.
)

```

### Parameters

This section describes some of the parameters you can set when you create an AsyncAI TTS. See the plugin reference links in the [Additional resources](#additional-resources) section for a complete list of all available parameters.

- **`model`** _(str | TTSModels)_ (optional) - Default: `async_flash_v1.0`: The AsyncAI TTS model to use. Defaults to "async_flash_v1.0". To learn more, see the [AsyncAI documentation](https://docs.async.com/text-to-speech-stream-16699696e0).

- **`voice`** _(str)_ (optional) - Default: `e0f39dc4-f691-4e78-bba5-5c636692cc04`: Voice identifier to use for generation. See the [voice library](https://async.com/developer/voice-library) for available voice IDs.

- **`language`** _(LanguageCode)_ (optional) - Default: `None`: [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for synthesis. For supported languages, see the [AsyncAI documentation](https://docs.async.com/text-to-speech-stream-16699696e0).

## Additional resources

The following resources provide more information about using AsyncAI with LiveKit Agents.

- **[AsyncAI docs](https://docs.async.com/welcome-to-async-voice-api-990330m0)**: AsyncAI TTS docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and AsyncAI TTS.
