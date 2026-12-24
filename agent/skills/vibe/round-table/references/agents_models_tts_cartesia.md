LiveKit docs › Build Agents › Models › TTS › Cartesia

---

# Cartesia TTS

> How to use Cartesia TTS with LiveKit Agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?tts=cartesia%2Fsonic-3)**: Create a new agent in your browser using cartesia/sonic-3

## Overview

Cartesia text-to-speech is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Cartesia plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#tts).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Cartesia TTS without a separate Cartesia API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model ID | Languages | EU endpoint |
| -------- | --------- | ------ |
| `cartesia/sonic-3` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-3-2026-01-12` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-3-latest` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-3.5` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-3.5-2026-05-04` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-3.6` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| `cartesia/sonic-3.6-2026-08-27` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| `cartesia/sonic-latest` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-preview` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| `cartesia/sonic` **RETIRED** (June 1, 2026; use `cartesia/sonic-3`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr` | ✓ |
| `cartesia/sonic-2` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `ko` | ✓ |
| `cartesia/sonic-3-2025-10-27` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| `cartesia/sonic-turbo` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `hi`, `ko` | ✓ |

> ⚠️ **Retired models**
> 
> Retired models are no longer accessible. If you're using a retired model, switch to a currently available model.

### Usage

To use Cartesia, use the `TTS` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="cartesia/sonic-3", 
        voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc", 
        language="en",
        extra_kwargs={
            "speed": 1.5,
            "volume": 1.2,
            "emotion": "excited"
        }
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "cartesia/sonic-3", 
        voice: "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc", 
        language: "en",
        modelOptions: {
            speed: 1.5,
            volume: 1.2,
            emotion: "excited"
        }
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

```

### Parameters

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`voice`** _(string)_: See [voices](#voices) for guidance on selecting a voice.

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for the input text. If not set, the model default applies.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the Cartesia TTS API. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

- **`fallback`** _(string | dict | list)_ (optional): One or more backup models that LiveKit Inference tries, in order, if this model fails. Each entry is a `"provider/model:voice"` string or an object with `model`, `voice`, and optional `extra_kwargs` fields. To learn more, see [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference).

In Node.js the `extra_kwargs` field is called `extraKwargs`.

LiveKit Inference tries [default fallback models](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models) last unless you [opt out](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models-opt-out).

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| emotion | `str` |  | Emotion control string. See [Emotion Controls](https://docs.cartesia.ai/build-with-cartesia/sonic-3/volume-speed-emotion#emotion-controls-beta) for supported values. |
| speed | `"slow" | "normal" | "fast" | float` |  | Speed of speech. Either a preset string or a numeric multiplier. See [Speed and Volume Controls](https://docs.cartesia.ai/build-with-cartesia/sonic-3/volume-speed-emotion#speed-and-volume-controls) for more information. |
| volume | `float` |  | Volume of speech. See [Speed and Volume Controls](https://docs.cartesia.ai/build-with-cartesia/sonic-3/volume-speed-emotion#speed-and-volume-controls) for more information. |
| duration | `float` |  | Target duration in seconds for the generated audio. |
| max_buffer_delay_ms | `int` |  | Maximum buffer delay in milliseconds before flushing a chunk. |
| add_timestamps | `bool` |  | Whether to include word-level timestamps in the response. |
| add_phoneme_timestamps | `bool` |  | Whether to include phoneme-level timestamps in the response. |
| use_normalized_timestamps | `bool` |  | Whether to return timestamps in normalized form. |

### Voices

LiveKit Inference supports all of the default "Cartesia Voices" available in the Cartesia API. You can explore the available voices in the [Cartesia voice library](https://play.cartesia.ai/voices) (free account required), and use the voice by copying its ID into your LiveKit agent session.

> ℹ️ **Custom & community voices**
> 
> Pre-existing custom Cartesia voices are not available through LiveKit Inference. To use these, create your own Cartesia account and use the [Cartesia plugin](https://docs.livekit.io/agents/models/tts/cartesia.md#plugin). To create a new custom voice through LiveKit, see [Custom voices](https://docs.livekit.io/agents/models/tts/custom-voices.md).

The following is a small sample of the Cartesia voices available in LiveKit Inference.

| Provider | Name | Description | Language | ID |
| -------- | ---- | ----------- | -------- | -------- |
| Cartesia | Blake | Energetic American adult male | `en-US` | `cartesia/sonic-3:a167e0f3-df7e-4d52-a9c3-f949145efdab` |
| Cartesia | Daniela | Calm and trusting Mexican female | `es-MX` | `cartesia/sonic-3:5c5ad5e7-1020-476b-8b91-fdcbe9cc313c` |
| Cartesia | Jacqueline | Confident, young American adult female | `en-US` | `cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc` |
| Cartesia | Robyn | Neutral, mature Australian female | `en-AU` | `cartesia/sonic-3:f31cc6a7-c1e8-4764-980c-60a361443dd1` |

### String descriptors

As a shortcut, you can also pass a descriptor with the [model ID](#inference) and voice directly to the `tts` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    tts="cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
    // ... llm, stt, vad, turnHandling, etc.
});

```

## Plugin

LiveKit's plugin support for Cartesia lets you connect directly to Cartesia's TTS API with your own API key.

Available in:
- [x] Node.js
- [x] Python

### Installation

Install the plugin from PyPI:

**Python**:

```shell
uv add "livekit-agents[cartesia]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-cartesia@1.x

```

### Authentication

The Cartesia plugin requires a [Cartesia API key](https://play.cartesia.ai/keys).

Set `CARTESIA_API_KEY` in your `.env` file.

### Usage

Use Cartesia TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.plugins import cartesia

session = AgentSession(
   tts=cartesia.TTS(
      model="sonic-3",
      voice="f786b574-daa5-4673-aa0c-cbe3e8534c02",
   )
   # ... llm, stt, etc.
)

```

---

**Node.js**:

```typescript
import * as cartesia from '@livekit/agents-plugin-cartesia';

const session = new voice.AgentSession({
    tts: new cartesia.TTS({
        model: "sonic-3",
        voice: "f786b574-daa5-4673-aa0c-cbe3e8534c02",
    }),
    // ... llm, stt, etc.
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference links in the [Additional resources](#additional-resources) section for a complete list of all available parameters.

- **`model`** _(string)_ (optional) - Default: `sonic-3`: ID of the model to use for generation. See [supported models](https://docs.cartesia.ai/build-with-cartesia/models/tts).

- **`voice`** _(string | list[float])_ (optional) - Default: `f786b574-daa5-4673-aa0c-cbe3e8534c02`: ID of the voice to use for generation, or an embedding array. See [official documentation](https://docs.cartesia.ai/api-reference/tts/tts#send.Generation%20Request.voice).

- **`language`** _(LanguageCode)_ (optional) - Default: `en`: [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for the input text. For a list of languages supported by model, see [supported models](https://docs.cartesia.ai/build-with-cartesia/models/tts).

- **`emotion`** _(string | list[string])_ (optional): Emotion of the speech. Pass a single value or a list of values. See [Emotion Controls](https://docs.cartesia.ai/build-with-cartesia/sonic-3/volume-speed-emotion#emotion-controls-beta) in the Cartesia docs for supported values.

- **`speed`** _(float)_ (optional) - Default: `1`: Speed of the speech. For `sonic-3`, the valid range is `0.6` to `1.5`. See [Speed and Volume Controls](https://docs.cartesia.ai/build-with-cartesia/sonic-3/volume-speed-emotion#speed-and-volume-controls) in the Cartesia docs.

- **`volume`** _(float)_ (optional) - Default: `1`: Volume of the speech. For `sonic-3`, the valid range is `0.5` to `2.0`. See [Speed and Volume Controls](https://docs.cartesia.ai/build-with-cartesia/sonic-3/volume-speed-emotion#speed-and-volume-controls) in the Cartesia docs.

- **`pronunciation_dict_id`** _(string)_ (optional): ID of a Cartesia pronunciation dictionary to apply when generating speech. Only supported for `sonic-3` models. To learn more, see [Custom pronunciations](https://docs.cartesia.ai/build-with-cartesia/sonic-3/custom-pronunciations) in the Cartesia docs.

In Node.js this parameter is called `pronunciationDictId`.

### Connection pooling

The Cartesia plugin keeps a single WebSocket open and reuses it across turns instead of reconnecting for each synthesis. After the first turn, the plugin reuses the open connection rather than repeating the TCP, TLS, and WebSocket handshakes, which lowers first-audio latency. Changing the model, voice, or other synthesis options at runtime reuses the same connection, because those values travel with each request.

Each time an agent starts, `AgentSession` calls the `prewarm()` method on the plugin to open the connection before the first turn. You don't need to call `prewarm()` yourself. To learn more, see [Model prewarming](https://docs.livekit.io/agents/server/options.md#model-prewarm). The method that releases the connection during cleanup depends on the SDK:

**Python**:

Call `aclose()` to release the connection during cleanup.

```python
from livekit.plugins import cartesia

tts = cartesia.TTS(
    model="sonic-3",
    voice="f786b574-daa5-4673-aa0c-cbe3e8534c02",
)

# Release the pooled connection when the job shuts down.
ctx.add_shutdown_callback(tts.aclose)

```

---

**Node.js**:

Call `close()` to drain the pool during cleanup. Calling `updateOptions` reconnects only when `apiKey`, `apiVersion`, or `baseUrl` changes.

```typescript
import { type JobContext, defineAgent, voice } from '@livekit/agents';
import * as cartesia from '@livekit/agents-plugin-cartesia';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const tts = new cartesia.TTS({
      model: 'sonic-3',
      voice: 'f786b574-daa5-4673-aa0c-cbe3e8534c02',
    });

    // Drain the pooled connection when the job shuts down.
    ctx.addShutdownCallback(() => tts.close());

    const session = new voice.AgentSession({
      tts,
      // ... llm, stt, etc.
    });

    // ... session.start(), etc.
  },
});

```

## Customizing pronunciation

Cartesia supports two approaches for customizing how `sonic-3` pronounces specific words. For full syntax details, see [Custom pronunciations](https://docs.cartesia.ai/build-with-cartesia/sonic-3/custom-pronunciations) in the Cartesia docs.

### Inline phoneme overrides

Insert `<<ˈ|IPA|symbols>>` syntax directly into the text the model speaks. Each `<<...>>` block is a pronunciation override expressed as `|`-separated International Phonetic Alphabet (IPA) symbols, with `ˈ` marking primary stress. Use this for one-off corrections of brand names or technical terms. For a Python example using `text_transforms.replace()`, see the [text transforms guide](https://docs.livekit.io/agents/multimodality/text.md#text-transforms).

### Pronunciation dictionaries

Create a reusable pronunciation dictionary in Cartesia's dashboard and pass its ID to the `pronunciation_dict_id` plugin parameter. Use this when you have many terms or want to share pronunciations across agents.

## Expressive mode

Cartesia's Sonic 3 and later models work with [expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md), where the LLM marks up its replies and LiveKit renders the delivery. For the model IDs, see [Supported providers](https://docs.livekit.io/agents/models/tts/expressive.md#supported-providers). Cartesia can set an emotional tone (for example excited, sad, angry, or calm), adjust pacing and volume, and insert pauses. Cartesia doesn't produce non-verbal sounds like laughs or sighs.

Turn it on with `expressive=True` on your `AgentSession`. To adjust the delivery, see [Customization](https://docs.livekit.io/agents/models/tts/expressive.md#customization). For static, whole-utterance control instead, set the `emotion`, `speed`, and `volume` [model parameters](#model-parameters) directly.

## Transcription timing

Cartesia TTS supports aligned transcription forwarding, which improves transcription synchronization in your frontend. Set `use_tts_aligned_transcript=True` in your `AgentSession` configuration to enable this feature. To learn more, see [the docs](https://docs.livekit.io/agents/build/text.md#tts-aligned-transcriptions).

## Additional resources

The following resources provide more information about using Cartesia with LiveKit Agents.

- **[Expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md)**: Let the LLM add emotion, pacing, and pauses to Cartesia speech automatically.

- **[Cartesia docs](https://docs.cartesia.ai/build-with-cartesia/models/tts)**: Cartesia TTS docs.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Cartesia TTS.

- **[Cartesia STT](https://docs.livekit.io/agents/models/stt/cartesia.md)**: Guide to the Cartesia STT plugin with LiveKit Agents.

- **[Prompting voice agents to sound more realistic](https://livekit.com/blog/prompting-voice-agents-to-sound-more-realistic)**: Tips for using emotion tagging and prompt design to make voice agents sound natural.

---

This document was rendered at 2026-12-24T14:31:41.292Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/cartesia.md](https://docs.livekit.io/agents/models/tts/cartesia.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).