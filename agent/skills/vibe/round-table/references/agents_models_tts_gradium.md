LiveKit docs › Build Agents › Models › TTS › Gradium

---

# Gradium TTS

> How to use the Gradium TTS with LiveKit Agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?tts=gradium%2Fdefault)**: Create a new agent in your browser using gradium/default

## Overview

Gradium text-to-speech is available in LiveKit Agents through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and the [Gradium plugin](#plugin). With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits. Pricing for LiveKit Inference is available on the [pricing page](https://livekit.com/pricing/inference#tts).

Gradium streams natural-sounding speech in English, French, German, Spanish, Portuguese, Italian, Dutch, Swedish, Norwegian, Finnish, Polish, Arabic, Hindi, Japanese, and Korean. Built-in text normalization handles the hard cases like phone numbers, dates, alphanumeric codes, and URLs that voice agents hit constantly. To learn more, see [Customizing pronunciation](#customizing-pronunciation).

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access Gradium TTS without a separate Gradium API key.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model ID | Languages | EU endpoint |
| -------- | --------- | ------ |
| `gradium/default` | `en`, `fr`, `de`, `es`, `pt`, `it`, `nl`, `sv`, `no`, `fi`, `pl`, `ar`, `hi`, `ja`, `ko` | ✓ |
| `gradium/gradium-tts-beta` | `en`, `fr`, `de`, `es`, `pt` | ✓ |

### Usage

To use Gradium, use the `TTS` class from the `inference` module:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="gradium/default",
        voice="4SZHfMpw-p46Ywgs",
        language="en"
    ),
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "gradium/default",
        voice: "4SZHfMpw-p46Ywgs",
        language: "en" 
    }),
    // ... llm, stt, vad, turnHandling, etc.
});

```

### Parameters

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`voice`** _(string)_ (optional): Gradium voice ID. If not set, LiveKit Inference uses a default voice. See [voices](#voices) for guidance on selecting a voice.

- **`language`** _(LanguageCode)_ (optional): [Language code](https://docs.livekit.io/agents/models/tts.md#language-codes) for the input text. With the `gradium/default` model, if you don't set `voice`, LiveKit Inference uses this to pick a default Gradium voice for the language. Gradium doesn't receive the language code. The voice sets the spoken language and the default text-rewriting rules.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the Gradium TTS API. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

- **`fallback`** _(string | dict | list)_ (optional): One or more backup models that LiveKit Inference tries, in order, if this model fails. Each entry is a `"provider/model:voice"` string or an object with `model`, `voice`, and optional `extra_kwargs` fields. To learn more, see [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference).

In Node.js the `extra_kwargs` field is called `extraKwargs`.

LiveKit Inference tries [default fallback models](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models) last unless you [opt out](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-default-models-opt-out).

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js):

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| temperature | `float` | `0.7` | Sampling temperature that controls the randomness of the model's output. Higher values make the output more random, while lower values make it more focused and deterministic. Range of valid values can vary by model.

 Valid values are between `0.0` and `1.4`. |
| cfg_coef | `float` | `2.0` | Voice similarity. Higher values stay closer to the target voice; very high values can introduce artifacts. Valid values are between `1.0` and `4.0`. |
| padding_bonus | `float` | `0.0` | Speech speed. Negative values are faster, positive values are slower. Valid values are between `-4.0` and `4.0`. |
| rewrite_rules | `string` |  | Rules for reading structured text such as phone numbers, dates, codes, and email addresses correctly. Pass a language code preset such as `"en"`, or use a custom comma-separated list of rule names. See [Customizing pronunciation](#customizing-pronunciation) below. |
| pronunciation_id | `string` |  | A pronunciation dictionary ID, applied for the whole session. See [Customizing pronunciation](#customizing-pronunciation) below. |

To learn more, see [Voice settings](https://docs.gradium.ai/guides/voice-settings) in the Gradium docs.

### Voices

LiveKit Inference supports all of the flagship voices available in the Gradium API. Alongside standard American, British, and Irish English, the catalog includes regional accents like Québécois French, Bavarian, Austrian German, Castilian, Mexican Spanish, Brazilian and European Portuguese, Belgian Dutch, and Egyptian and Saudi Arabic so you can match a voice to the region and accent your agent serves. Explore the available voices in the [Gradium voice library](https://docs.gradium.ai/guides/voices/flagship-voices), and use the voice by copying its ID into your LiveKit agent session.

Each Gradium voice speaks a specific language, so choose a voice for the language your agent speaks. With the `gradium/default` model, if you set `language` without a voice, LiveKit Inference uses a default Gradium voice for that language. If you set neither, it uses an English voice.

> ℹ️ **Custom & community voices**
> 
> Pre-existing custom and community Gradium voices are not available through LiveKit Inference. To use these, create your own Gradium account and use the [Gradium plugin](https://docs.livekit.io/agents/models/tts/gradium.md#plugin).

The following is a small sample of the Gradium voices available in LiveKit Inference.

| Provider | Name | Description | Language | ID |
| -------- | ---- | ----------- | -------- | -------- |
| Gradium | Nora | Crisp articulation, a lightly focused timbre and quick, to-the-point phrasing that keeps sentences tight | `en-US` | `gradium/default:Tlp11Ya34Q22gf67` |
| Gradium | Owen | Clear, crisp American voice with a polite, composed manner and a youthful edge | `en-US` | `gradium/default:3ZFJotntJMBwFIHQ` |
| Gradium | Lilou | A young Parisian voice, buoyant and tender with rippling laughter, a light-hearted support voice that smiles while it helps | `fr-FR` | `gradium/default:4iKxBtHBRzr1YOph` |
| Gradium | Timothée | Light, airy French voice with a patient, attentive manner and a lively pitch | `fr-FR` | `gradium/default:x7b22W95zSLZopBh` |
| Gradium | Merle | Bright, direct young German voice with a dry, clean tone and clear consonants | `de-DE` | `gradium/default:vPz7kQwIwbhPZLcC` |
| Gradium | Malte | Rounded and settled, with gentle phrase endings and consonants that survive a handset | `de-DE` | `gradium/default:hiWKdsc3Lvgt91t3` |
| Gradium | Alicia | Rounded and softly resonant, settling low in the range, with phrases that land gently and an apology that sounds genuinely meant | `es-ES` | `gradium/default:4701YgRXjkBcg6sL` |
| Gradium | Jacobo | Clear, smooth Castilian voice in a comfortable middle register | `es-ES` | `gradium/default:0ZeGeVkXIbNr2MSq` |
| Gradium | Bianca | A bright, welcoming Brazilian Portuguese adult voice with the warmth of a great receptionist | `pt-BR` | `gradium/default:uCqxlQCKi8sPHwG2` |
| Gradium | Renan | Low, calm Brazilian Portuguese voice with a dry, direct tone | `pt-BR` | `gradium/default:ZZBDmAcLvpNP7vT0` |
| Gradium | Giulia | Confident, helpful Italian voice with a slightly rough, textured edge | `it-IT` | `gradium/default:63hMklyfBFgOe0Im` |
| Gradium | Luca | Steady, trustworthy Italian male voice, dry and direct without sounding cold | `it-IT` | `gradium/default:BxI28qurKTzagdm8` |
| Gradium | Lieke | Even-tempered and cheerful, this mid-pitched voice glides through each sentence with a friendly, steady flow | `nl-NL` | `gradium/default:XopA6WXcSc3GnEmV` |
| Gradium | Ruud | Steady, trustworthy Dutch voice, soft and gentle with a calm delivery | `nl-NL` | `gradium/default:KlTgXqaAfoQyiCCs` |
| Gradium | Elin | Calm, full Swedish voice with a reassuring, attentive manner | `sv-SE` | `gradium/default:7JClCppPHMvMUTAz` |
| Gradium | Fredrik | Lower and steady, with a calm, reassuring manner that makes problems sound solvable | `sv-SE` | `gradium/default:h3eV32E3eQhK6fq7` |
| Gradium | Sigrid | Calm, reassuring young Norwegian voice with a dry, direct delivery | `no-NO` | `gradium/default:deRby7vRyzsOGJcI` |
| Gradium | Kjetil | Calm, reassuring Norwegian voice with a rough, textured sound | `no-NO` | `gradium/default:43ZbaUGrnA3H4fWf` |
| Gradium | Aino | Bright, welcoming young Finnish voice with a dry, direct delivery that sits a little low | `fi-FI` | `gradium/default:GaFJ6DaiBtM9Q0ur` |
| Gradium | Jukka | A low, composed voice that stays calm under pressure and reassures without fuss | `fi-FI` | `gradium/default:utAH1IbRfsFnE9Yk` |
| Gradium | Zofia | Bright, crisp Polish voice with a calm and reassuring tone | `pl-PL` | `gradium/default:GuuodYmfZqH61fGV` |
| Gradium | Marek | Steady, direct Polish voice with a dry, trustworthy delivery | `pl-PL` | `gradium/default:KHegGmlAsGfa0uIa` |
| Gradium | Sumayya | Warm, rounded Standard Arabic voice, bright and welcoming in a fuller, lower register | `ar` | `gradium/default:UtUE9ngy90ge8Gh7` |
| Gradium | Hamza | Warm, rounded Standard Arabic voice with a steady, trustworthy manner | `ar` | `gradium/default:gYbsUegByIyPiLpG` |
| Gradium | Priya | Bright, welcoming Standard Hindi voice, lower than most, with a dry, direct delivery | `hi-IN` | `gradium/default:jFWJL3QSYTW93PXP` |
| Gradium | Rahul | Soft, gentle Standard Hindi voice with a steady, trustworthy manner | `hi-IN` | `gradium/default:PvPzJDkSRwW4LuQK` |
| Gradium | Haruka | Cheerful, upbeat Standard Japanese voice with a darker, fuller tone than most | `ja-JP` | `gradium/default:DKEh7gWf5QisCWB8` |
| Gradium | Haruto | Warm, friendly Standard Japanese voice, low, clear and smooth | `ja-JP` | `gradium/default:oTELpIPLXz0V1T0X` |
| Gradium | Jiwoo | Warm, rounded Standard Korean voice with a confident, helpful manner | `ko-KR` | `gradium/default:BBwe9Y6h3FzVKDRd` |
| Gradium | Minjun | Breathy, lower than average Standard Korean voice with a calm, reassuring manner | `ko-KR` | `gradium/default:PUVKtsb1Xcuegyy2` |

### String descriptors

As a shortcut, you can also pass a descriptor with the [model ID](#inference) and voice directly to the `tts` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    tts="gradium/default:4SZHfMpw-p46Ywgs",
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "gradium/default:4SZHfMpw-p46Ywgs",
    // ... tts, stt, vad, turnHandling, etc.
});

```

## Plugin

Available in:
- [ ] Node.js
- [x] Python

This plugin allows you to use [Gradium](https://gradium.ai) as a TTS provider for your voice agents.

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[gradium]~=1.8"

```

### Authentication

The Gradium plugin requires a [Gradium API key](https://studio.gradium.ai/platform/api-keys).

Set `GRADIUM_API_KEY` in your `.env` file:

```shell
GRADIUM_API_KEY=<your-gradium-api-key>

```

### Usage

Use Gradium TTS within an `AgentSession` or as a standalone speech generator. For example, you can use this TTS in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit.agents import AgentSession
from livekit.plugins import gradium

session = AgentSession(
    tts=gradium.TTS(
        model_name="default",
        voice_id="YTpq7expH9539ERJ",
    ),
    # ... llm, stt, etc.
)

```

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/gradium/index.html#livekit.plugins.gradium.TTS) for a complete list of all available parameters.

- **`api_key`** _(string)_ (optional) - Environment: `GRADIUM_API_KEY`: Gradium API key. Required if the environment variable isn't set.

- **`model_name`** _(string)_ (optional) - Default: `default`: Gradium TTS model to use. Set to `gradium-tts-beta` to try Gradium's newest model.

- **`voice`** _(string)_ (optional): Speaker voice. You can also set this at runtime with `update_options(voice="...")`. Set either `voice` or `voice_id`, not both. Passing both, to the constructor or to `update_options()`, raises a `ValueError` exception.

- **`voice_id`** _(string)_ (optional) - Default: `vjFyp2BcCyTlUmYb`: Gradium TTS voice ID to use. The default is Gradium's Everly voice (`en-us`), used when neither `voice` nor `voice_id` is set. You can also set this at runtime with `update_options(voice_id="...")`.

- **`pronunciation_id`** _(string)_ (optional): ID of a Gradium pronunciation dictionary to apply when generating speech. To learn more, see [Pronunciation Dictionaries](https://docs.gradium.ai/guides/text-to-speech#pronunciation-dictionaries).

- **`json_config`** _(dict[str, Any])_ (optional): Defines advanced options for Gradium TTS such as speed, rewrite rules, and more. The plugin passes the dictionary through to Gradium without validating its contents. For available options, see the [Gradium API docs](https://gradium.ai/api_docs.html#tag/Documentation/Advanced-Options). You can also set this at runtime with `update_options(json_config={...})`.

Only `voice`, `voice_id`, and `json_config` can be changed at runtime with `update_options()`, and the new values apply to speech generated after the call. Set every other parameter when you construct the `TTS` instance. When you set `voice` or `voice_id` with `update_options()`, the plugin clears the other one.

## Customizing pronunciation

Gradium supports two approaches for controlling how specific text is spoken. To learn more, see [Text rewriting rules](https://docs.gradium.ai/guides/text-rewriting) and [Voice settings](https://docs.gradium.ai/guides/voice-settings) in the Gradium docs.

### Text rewriting rules

Voice agents spend much of their time reading back text that was never written to be spoken: phone numbers, dates, order codes, number plates, and email addresses. Gradium normalizes these before synthesis, so the LLM does not have to spell them out. If the voice has a language, Gradium applies the rules for that language by default. To choose the rules yourself, pass a language code to `rewrite_rules`:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="gradium/default",
        voice="4SZHfMpw-p46Ywgs",
        extra_kwargs={
            "rewrite_rules": "en",
        },
    ),
    # ... llm, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "gradium/default",
        voice: "4SZHfMpw-p46Ywgs",
        modelOptions: {
            rewrite_rules: "en",
        },
    }),
    // ... llm, stt, vad, turnHandling, etc.
});

```

Presets are available for `en`, `fr`, `fr-be`, `fr-ch`, `de`, `es`, `pt`, `it`, `nl`, `sv`, `no`, `fi`, `pl`, `ar`, `hi`, `ja`, and `ko`. To apply a subset instead of a whole preset, pass a comma-separated list of individual rule names. For the current rules and what each one covers, see [Text rewriting rules](https://docs.gradium.ai/guides/text-rewriting) in the Gradium docs.

### Pronunciation dictionaries

Create a reusable pronunciation dictionary in Gradium for brand names, product names, and domain-specific terms, then pass its ID in `pronunciation_id`. Each rule maps a written form to the way it should be spoken. For example, a rule can rewrite `"Gradium"` as `"Grey-dee-um"`. The dictionary applies for the whole session, so every mention is consistent. Use this when you have many terms or want to share pronunciations across agents. Create and manage dictionaries in [Gradium Studio](https://studio.gradium.ai/) or with the [pronunciations API](https://docs.gradium.ai/api-reference/endpoint/create-pronunciation).

## Additional resources

The following resources provide more information about using Gradium with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-gradium/)**: The `livekit-plugins-gradium` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/gradium/index.html#livekit.plugins.gradium.TTS)**: Reference for the Gradium TTS plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-gradium)**: View the source or contribute to the LiveKit Gradium TTS plugin.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and Gradium TTS.

- **[Gradium docs](https://gradium.ai/)**: Gradium API documentation.

- **[Gradium STT](https://docs.livekit.io/agents/models/stt/gradium.md)**: Guide to the Gradium STT plugin with LiveKit Agents.

---

This document was rendered at 2026-12-24T14:31:41.670Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/gradium.md](https://docs.livekit.io/agents/models/tts/gradium.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).