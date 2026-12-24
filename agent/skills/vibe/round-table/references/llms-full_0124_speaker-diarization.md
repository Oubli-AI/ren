
## Speaker diarization

Available in:
- [x] Node.js
- [x] Python

## Overview

Speaker diarization identifies which speaker is talking at each point in a single audio track. A diarization-capable STT groups speech by voice and labels each transcript with a speaker identifier, such as `S1` or `A`.

In apps like video conferencing, each person joins from their own device and publishes their own audio track. You already know who's speaking from the track. Diarization matters when several people share one microphone. This is common in physical AI, where a robot or device hears everyone in the room through its own microphones. Examples include the following:

- A humanoid or service robot that people talk to in a shared space.
- An in-store kiosk, drive-thru, or reception device with bystanders nearby.
- An in-car, smart home, or conference room assistant shared by a group.

With diarization, your agent can tell these voices apart, address the right person, and ignore background chatter.

> ℹ️ **Diarization isn't identification**
> 
> A speaker label tells you that two utterances came from the same voice, not who that person is. The provider assigns labels in the order it first hears each voice, and they apply only within the current session. `S1` in one session has no relation to `S1` in another.

## Enable diarization

Diarization is off by default for most providers. To turn it on, set the provider's diarization option. Option names vary by provider. For each provider's option, see [Supported providers](#providers).

With [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), pass the option in `extra_kwargs` (`modelOptions` in Node.js). The following example enables diarization for Deepgram:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/nova-3",
        language="en",
        extra_kwargs={"diarize": True},
    ),
    # ... llm, tts, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: 'deepgram/nova-3',
        language: 'en',
        modelOptions: { diarize: true },
    }),
    // ... llm, tts, etc.
});

```

With a plugin, pass the diarization parameter to the `STT` constructor instead. For example, `deepgram.STT(enable_diarization=True)`.

When diarization is on, the STT reports `capabilities.diarization` as `True`.

## Read speaker labels

The speaker label appears as `speaker_id` (`speakerId` in Node.js) on each transcript's `SpeechData`, on individual words when the provider labels them, and on the [`user_input_transcribed`](https://docs.livekit.io/reference/agents/events.md#user_input_transcribed) session event. It's empty when the provider can't attribute an utterance. This is common for interim transcripts and very short utterances.

The following example logs each final transcript with its speaker:

**Python**:

```python
@session.on("user_input_transcribed")
def on_user_input_transcribed(event):
    if event.is_final:
        print(f"[{event.speaker_id}] {event.transcript}")

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

session.on(voice.AgentSessionEventTypes.UserInputTranscribed, (event) => {
    if (event.isFinal) {
        console.log(`[${event.speakerId}] ${event.transcript}`);
    }
});

```

Speaker labels don't reach the LLM on their own. To act on them in the conversation, use [primary speaker detection](#multispeakeradapter) or format the transcript yourself in the [STT node](https://docs.livekit.io/agents/build/nodes.md#stt_node).

## Primary speaker detection

Available in:
- [ ] Node.js
- [x] Python

Most agents talk to one person at a time, even when others are audible. `MultiSpeakerAdapter` wraps a diarization-enabled STT and identifies the primary speaker based on audio level: the voice that's consistently loudest, usually the person closest to the microphone. A different speaker becomes primary only when they're clearly louder, or after the current primary speaker has been silent for about a minute.

You can label background speech so the LLM knows who said what, or suppress it so only the primary speaker reaches the LLM. The following example labels background speech:

```python
from livekit.agents import AgentSession, inference, stt

session = AgentSession(
    stt=stt.MultiSpeakerAdapter(
        stt=inference.STT(
            model="deepgram/nova-3",
            language="en",
            extra_kwargs={"diarize": True},
        ),
        background_format="[Background speaker {speaker_id}] {text}",
    ),
    # ... llm, tts, etc.
)

```

When you label background speech, explain the labels in your agent's instructions. For example: "Messages that start with [Background speaker] come from other people nearby. Don't respond to them unless the user refers to them."

`MultiSpeakerAdapter` accepts the following parameters:

- **`stt`** _(STT)_: The STT to wrap. Diarization must be enabled on it, or the adapter raises a `ValueError`.

- **`detect_primary_speaker`** _(bool)_ (optional) - Default: `True`: Whether to detect the primary speaker. When `False`, transcripts pass through unchanged.

- **`suppress_background_speaker`** _(bool)_ (optional) - Default: `False`: Whether to drop transcripts from speakers other than the primary speaker.

- **`primary_format`** _(str)_ (optional) - Default: `{text}`: Format for the primary speaker's transcripts. Supports the `{text}` and `{speaker_id}` placeholders.

- **`background_format`** _(str)_ (optional) - Default: `{text}`: Format for other speakers' transcripts. Supports the `{text}` and `{speaker_id}` placeholders.

- **`primary_detection_options`** _(PrimarySpeakerDetectionOptions)_ (optional): Tuning for primary speaker detection, such as how much louder a new speaker must be to take over. The defaults suit most environments. To learn more, see the [Python reference](https://docs.livekit.io/reference/python/livekit/agents/stt/#livekit.agents.stt.MultiSpeakerAdapter).

## Supported providers

The following STT providers support diarization in LiveKit Agents. For more diarization options, such as a maximum speaker count, see each provider's page.

### LiveKit Inference

Speaker labels from LiveKit Inference are available in Python and Node.js:

| Provider | Models | Option |
| --- | --- | --- |
| [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md#speaker-diarization) | All models | `speaker_labels: True` |
| [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md#speaker-diarization) | Nova-3 and Nova-2 | `diarize: True` |
| [Soniox](https://docs.livekit.io/agents/models/stt/soniox.md#inference-diarization) | `soniox/stt-rt-v6` | `enable_speaker_diarization: True` |
| [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md#speaker-diarization) | All models | `diarization: "speaker"` |
| [SpaceXAI](https://docs.livekit.io/agents/models/stt/spacexai.md#speaker-diarization) | `xai/stt-1` and `xai/stt-2` | `diarize: True` |

### Plugins

Pass the parameter to the `STT` constructor. Node.js parameters use camelCase:

| Plugin | Parameter | Speaker labels |
| --- | --- | --- |
| [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md#speaker-diarization) | `speaker_labels=True` | Python, Node.js |
| [Deepgram](https://docs.livekit.io/agents/models/stt/deepgram.md#speaker-diarization) | `enable_diarization=True` | Python |
| [NVIDIA Riva](https://docs.livekit.io/agents/models/stt/nvidia.md#speaker-diarization) | `enable_diarization=True` | Python |
| [Smallest AI](https://docs.livekit.io/agents/models/stt/smallestai.md#speaker-diarization) | `diarize=True` | Python |
| [Soniox](https://docs.livekit.io/agents/models/stt/soniox.md#speaker-diarization) | `enable_speaker_diarization=True` | Python, Node.js |
| [SpaceXAI](https://docs.livekit.io/agents/models/stt/spacexai.md#speaker-diarization) | `enable_diarization=True` | Python |
| [Speechmatics](https://docs.livekit.io/agents/models/stt/speechmatics.md#speaker-diarization) | `enable_diarization=True` (default) | Python |
| [Zoom Scribe](https://docs.livekit.io/agents/models/stt/zoom.md#speaker-diarization) | `diarization=True` | Python |

To get speaker labels from Deepgram or SpaceXAI in Node.js, use LiveKit Inference.

## Limitations

Keep the following limitations in mind:

- **Accuracy**: Similar voices, overlapping speech, and noisy audio can merge or split speakers.
- **Streaming only**: Diarization requires a streaming STT. It isn't available through `StreamAdapter`.
- **Fallback**: A [`FallbackAdapter`](https://docs.livekit.io/agents/logic/fallback-strategies.md#fallback-adapter) supports diarization only if every STT in it has diarization enabled.
- **Interruptions**: Suppressing background speakers filters transcripts, not audio. Background voices can still [interrupt](https://docs.livekit.io/agents/logic/turns.md#interruptions) the agent.

## Additional resources

- **[Voice interactions for robots](https://docs.livekit.io/robotics/start/use-cases/voice.md)**: Add voice control to a robot with LiveKit Agents.

- **[STT models overview](https://docs.livekit.io/agents/models/stt.md)**: Browse all available STT models and providers.

- **[MultiSpeakerAdapter reference](https://docs.livekit.io/reference/python/livekit/agents/stt/#livekit.agents.stt.MultiSpeakerAdapter)**: Python reference for the `MultiSpeakerAdapter` class.

---

#### TTS

---

## Text-to-speech (TTS) models overview

## Overview

Voice agent speech is produced by a TTS model, configured with a voice profile that specifies tone, accent, and other qualitative characteristics of the speech. The TTS model runs on output from an [LLM](https://docs.livekit.io/agents/models/llm.md) model to speak the agent response to the user.

You can choose a voice model served through LiveKit Inference, included with LiveKit Cloud. With LiveKit Inference, your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you prefer to manage billing and rate limits yourself, or need access to a provider not currently available through LiveKit Inference.

## LiveKit Inference

LiveKit Inference provides a curated set of TTS models with managed billing and rate limits. Each model comes with a limited selection of [Suggested voices](#voices), plus a wider selection through each provider's documentation.

### Models

The following models are available in [LiveKit Inference](https://docs.livekit.io/agents/models.md#inference). Refer to the guide for each model for more details on additional configuration options.

For setup and voice configuration, see the [Rime TTS guide](https://docs.livekit.io/agents/models/tts/rime.md).

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [AssemblyAI](https://docs.livekit.io/agents/models/tts/assemblyai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| AssemblyAI TTS 1 | `assemblyai/assemblyai-tts-1` | `en`, `es`, `de`, `fr`, `it`, `pt` | ✓ |
| AssemblyAI TTS 1.1 | `assemblyai/assemblyai-tts-1-1` | `en`, `es`, `de`, `fr`, `it`, `pt`, `af`, `ar`, `ca`, `da`, `fi`, `he`, `hi`, `ja`, `ko`, `nl`, `no`, `ro`, `ru`, `sv`, `tr`, `ur`, `vi`, `yue`, `zh` | ✓ |

#### [Cartesia](https://docs.livekit.io/agents/models/tts/cartesia.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Sonic 3 | `cartesia/sonic-3` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3 (2026-01-12) | `cartesia/sonic-3-2026-01-12` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3 Latest | `cartesia/sonic-3-latest` | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3.5 | `cartesia/sonic-3.5` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3.5 (2026-05-04) | `cartesia/sonic-3.5-2026-05-04` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic 3.6 | `cartesia/sonic-3.6` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| Sonic 3.6 (2026-08-27) | `cartesia/sonic-3.6-2026-08-27` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| Sonic Latest | `cartesia/sonic-latest` | `en`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic Preview | `cartesia/sonic-preview` | `en`, `fr`, `de`, `es`, `ja`, `pt`, `zh`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa`, `or`, `ur` | ✓ |
| Sonic | `cartesia/sonic` **RETIRED** (June 1, 2026; use `cartesia/sonic-3`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `hi`, `it`, `ko`, `nl`, `pl`, `ru`, `sv`, `tr` | ✓ |
| Sonic 2 | `cartesia/sonic-2` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `ko` | ✓ |
| Sonic 3 (2025-10-27) | `cartesia/sonic-3-2025-10-27` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `de`, `es`, `fr`, `ja`, `pt`, `zh`, `hi`, `ko`, `it`, `nl`, `pl`, `ru`, `sv`, `tr`, `tl`, `bg`, `ro`, `ar`, `cs`, `el`, `fi`, `hr`, `ms`, `sk`, `da`, `ta`, `uk`, `hu`, `no`, `vi`, `bn`, `th`, `he`, `ka`, `id`, `te`, `gu`, `kn`, `ml`, `mr`, `pa` | ✓ |
| Sonic Turbo | `cartesia/sonic-turbo` **RETIRED** (October 20, 2026; use `cartesia/sonic-3.5`) | `en`, `fr`, `de`, `es`, `pt`, `zh`, `ja`, `hi`, `ko` | ✓ |

#### [Deepgram](https://docs.livekit.io/agents/models/tts/deepgram.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Aura-2 | `deepgram/aura-2` | `en`, `en-US`, `en-PH`, `en-GB`, `en-AU`, `es`, `es-CO`, `es-MX`, `es-ES`, `es-419`, `es-AR`, `nl`, `nl-NL`, `fr`, `fr-FR`, `de`, `de-DE`, `it`, `it-IT`, `ja`, `ja-JP` | ✓ |
| Flux TTS | `deepgram/flux-tts` | `en`, `en-US`, `en-GB`, `en-AU`, `en-IN` | ✓ |
| Aura-1 | `deepgram/aura` **RETIRED** (February 13, 2026; use `deepgram/aura-2`) | `en`, `en-US`, `en-IE`, `en-GB` |  |

#### [Fish Audio](https://docs.livekit.io/agents/models/tts/fishaudio.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Drama 3 | `fishaudio/drama-3` | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |
| S2 Pro | `fishaudio/s2-pro` | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |
| S2.1 Pro | `fishaudio/s2.1-pro` | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |
| S3 Pro | `fishaudio/s3-pro` | `en`, `ja`, `de`, `ko`, `es`, `ru`, `ar`, `fr`, `pt`, `hi`, `zh`, `bn`, `tr`, `id`, `vi`, `th`, `el`, `pl`, `nl`, `it`, `cs`, `az`, `sh`, `sq`, `he`, `fa` |  |
| S2.1 Pro Free | `fishaudio/s2.1-pro-free` **RETIRED** (September 25, 2026; use `fishaudio/s2.1-pro`) | `en`, `zh`, `ja`, `de`, `fr`, `es`, `ko`, `ar`, `ru`, `nl`, `it`, `pl`, `pt` |  |

#### [Gemini](https://docs.livekit.io/agents/models/tts/gemini.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Gemini 3.8 Flash-Lite TTS | `google/gemini-3.8-flash-lite-tts` | `en`, `ace`, `af`, `ak`, `am`, `hy`, `as`, `awa`, `ban`, `bn`, `bjn`, `eu`, `be`, `bho`, `bs`, `bug`, `bg`, `yue`, `ca`, `ceb`, `ckb`, `hne`, `zh`, `hr`, `cs`, `da`, `nl`, `arz`, `et`, `fil`, `fr`, `gl`, `lg`, `ka`, `de`, `el`, `gu`, `ht`, `mn`, `ha`, `he`, `hi`, `hu`, `is`, `ilo`, `id`, `fa`, `it`, `ja`, `jv`, `kam`, `kn`, `ks`, `kk`, `km`, `ki`, `rw`, `kg`, `ko`, `ky`, `lo`, `ln`, `mk`, `mag`, `mai`, `ml`, `mt`, `mni`, `mr`, `min`, `lus`, `ne`, `fuv`, `az`, `nso`, `uz`, `nb`, `no`, `nn`, `ny`, `or`, `pl`, `pt`, `pa`, `ro`, `ru`, `sat`, `sr`, `si`, `sk`, `ps`, `es`, `ar`, `lv`, `ms`, `ta`, `te`, `vi` |  |
| Gemini 3.8 Flash TTS | `google/gemini-3.8-flash-tts` | `en`, `ace`, `af`, `ak`, `am`, `hy`, `as`, `awa`, `ban`, `bn`, `bjn`, `ba`, `eu`, `be`, `bem`, `bho`, `bs`, `bug`, `bg`, `my`, `yue`, `ca`, `ceb`, `ckb`, `hne`, `zh`, `crh`, `hr`, `cs`, `da`, `nl`, `dyu`, `dz`, `arz`, `et`, `fil`, `fi`, `fr`, `gl`, `lg`, `ka`, `de`, `el`, `gn`, `gu`, `ht`, `mn`, `ha`, `he`, `hi`, `hu`, `is`, `ig`, `ilo`, `id`, `fa`, `it`, `ja`, `jv`, `kab`, `kam`, `kn`, `ks`, `kk`, `km`, `ki`, `rw`, `kg`, `ko`, `ky`, `lo`, `ltg`, `ln`, `lt`, `lb`, `mk`, `mag`, `mai`, `ml`, `mt`, `mni`, `mr`, `min`, `lus`, `ne`, `fuv`, `az`, `nso`, `uz`, `nb`, `no`, `nn`, `ny`, `oc`, `or`, `pag`, `pl`, `pt`, `pa`, `ro`, `ru`, `sat`, `sr`, `sd`, `si`, `sk`, `sl`, `so`, `ps`, `st`, `es`, `ar`, `lv`, `ms`, `sw`, `ss`, `sv`, `tg`, `ta`, `te`, `th`, `ti`, `sq`, `ug`, `vi` |  |

#### [Gradium](https://docs.livekit.io/agents/models/tts/gradium.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Gradium TTS | `gradium/default` | `en`, `fr`, `de`, `es`, `pt`, `it`, `nl`, `sv`, `no`, `fi`, `pl`, `ar`, `hi`, `ja`, `ko` | ✓ |
| Gradium TTS Beta | `gradium/gradium-tts-beta` | `en`, `fr`, `de`, `es`, `pt` | ✓ |

#### [Inworld](https://docs.livekit.io/agents/models/tts/inworld.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Realtime TTS 2.0 | `inworld/inworld-tts-2` | `en`, `zh`, `ja`, `ko`, `ru`, `it`, `es`, `pt`, `fr`, `de`, `pl`, `nl`, `hi`, `he`, `ar`, `af`, `sq`, `am`, `hy`, `as`, `az`, `eu`, `be`, `bn`, `bg`, `my`, `yue`, `ca`, `ceb`, `hr`, `cs`, `da`, `yih`, `arz`, `et`, `fil`, `fi`, `gl`, `gbm`, `ka`, `el`, `gu`, `afb`, `ht`, `acw`, `hu`, `is`, `id`, `jv`, `kn`, `kk`, `kok`, `lo`, `lv`, `ayl`, `lt`, `lb`, `mk`, `mai`, `mg`, `ms`, `ml`, `mr`, `mn`, `ars`, `ne`, `uzn`, `nb`, `nn`, `or`, `acx`, `ps`, `fa`, `pms`, `pa`, `ro`, `sr`, `sd`, `si`, `sk`, `sl`, `sw`, `sv`, `ta`, `te`, `th`, `aeb`, `tr`, `uk`, `ur`, `uz`, `vi`, `vro`, `cy` | ✓ |
| Realtime TTS 2.0 Flash | `inworld/inworld-tts-2-flash` | `en`, `zh`, `ja`, `ko`, `ru`, `it`, `es`, `pt`, `fr`, `de`, `pl`, `nl`, `hi`, `he`, `ar`, `af`, `sq`, `am`, `hy`, `as`, `az`, `eu`, `be`, `bn`, `bg`, `my`, `yue`, `ca`, `ceb`, `hr`, `cs`, `da`, `yih`, `arz`, `et`, `fil`, `fi`, `gl`, `gbm`, `ka`, `el`, `gu`, `afb`, `ht`, `acw`, `hu`, `is`, `id`, `jv`, `kn`, `kk`, `kok`, `lo`, `lv`, `ayl`, `lt`, `lb`, `mk`, `mai`, `mg`, `ms`, `ml`, `mr`, `mn`, `ars`, `ne`, `uzn`, `nb`, `nn`, `or`, `acx`, `ps`, `fa`, `pms`, `pa`, `ro`, `sr`, `sd`, `si`, `sk`, `sl`, `sw`, `sv`, `ta`, `te`, `th`, `aeb`, `tr`, `uk`, `ur`, `uz`, `vi`, `vro`, `cy` |  |
| Realtime TTS | `inworld/inworld-tts-1` **RETIRED** (June 1, 2026; use `inworld/inworld-tts-2-flash`) | `en`, `es`, `fr`, `ko`, `nl`, `zh`, `de`, `it`, `ja`, `pl`, `pt`, `ru`, `hi`, `he`, `ar` |  |
| Realtime TTS Max | `inworld/inworld-tts-1-max` **RETIRED** (June 1, 2026; use `inworld/inworld-tts-2`) | `en`, `es`, `fr`, `ko`, `nl`, `zh`, `de`, `it`, `ja`, `pl`, `pt`, `ru`, `hi`, `he`, `ar` |  |

#### [Microsoft AI](https://docs.livekit.io/agents/models/tts/microsoft-ai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| MAI-Voice-2 | `microsoft/mai-voice-2` | `de`, `en`, `es`, `fr`, `hi`, `hu`, `it`, `ko`, `nl`, `pt`, `ro`, `ru`, `th`, `tr`, `zh` |  |

#### [Rime](https://docs.livekit.io/agents/models/tts/rime.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Coda | `rime/coda` | `en`, `es`, `fr`, `de`, `hi`, `ja`, `pt`, `ar` |  |
| Mist v3 | `rime/mistv3` | `en`, `es`, `fr`, `de`, `hi` |  |
| Arcana | `rime/arcana` **RETIRED** (August 19, 2026; use `rime/coda`) | `en`, `es`, `fr`, `de`, `hi`, `he`, `ja`, `pt`, `ar` |  |
| Mist | `rime/mist` **RETIRED** (October 1, 2026; use `rime/mistv3`) | `en` |  |
| Mist v2 | `rime/mistv2` **RETIRED** (October 1, 2026; use `rime/mistv3`) | `en`, `es`, `fr`, `de` |  |

#### [SpaceXAI](https://docs.livekit.io/agents/models/tts/spacexai.md)

| Model name | Model ID | Languages | EU endpoint |
| ---------- | -------- | --------- | ------ |
| Text to Speech | `xai/tts-1` | `auto`, `en`, `ar-EG`, `ar-SA`, `ar-AE`, `bn`, `zh`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `pt-BR`, `pt-PT`, `ru`, `es-MX`, `es-ES`, `tr`, `vi` | ✓ |

> ⚠️ **Retired models**
> 
> Retired models are no longer accessible. If you're using a retired model, switch to a currently available model.

### Custom voices

You can create and use custom voices with LiveKit Inference. Upload or record a sample, and LiveKit clones it to all [supported TTS providers](https://docs.livekit.io/agents/models/tts/custom-voices.md#providers) on your plan. You can then use the clone in your agent sessions with any of those providers.

- **[Custom voices](https://docs.livekit.io/agents/models/tts/custom-voices.md)**: Create voice clones from short audio samples.

### Expressive mode

Expressive mode lets the LLM add emotion, pacing, and non-verbal sounds to your agent's speech automatically, using markup that LiveKit renders through the TTS. It's available for supported providers on LiveKit Inference.

- **[Expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md)**: Add emotion, pacing, and non-verbal sounds automatically.

### Suggested voices

The following voices are good choices for overall quality and performance. Each provider has a much larger selection of voices to choose from, which you can find in their documentation. In addition to the voices below, you can choose to use other TTS provider voices through LiveKit Inference.

Click the copy icon to copy the voice ID to use in your agent session.

| Provider | Name | Description | Language | ID |
| -------- | ---- | ----------- | -------- | -------- |
| Cartesia | Blake | Energetic American adult male | `en-US` | `cartesia/sonic-3:a167e0f3-df7e-4d52-a9c3-f949145efdab` |
| Cartesia | Daniela | Calm and trusting Mexican female | `es-MX` | `cartesia/sonic-3:5c5ad5e7-1020-476b-8b91-fdcbe9cc313c` |
| Cartesia | Jacqueline | Confident, young American adult female | `en-US` | `cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc` |
| Cartesia | Robyn | Neutral, mature Australian female | `en-AU` | `cartesia/sonic-3:f31cc6a7-c1e8-4764-980c-60a361443dd1` |
| Deepgram | Apollo | Comfortable, casual male | `en-US` | `deepgram/aura-2:apollo` |
| Deepgram | Athena | Smooth, professional female | `en-US` | `deepgram/aura-2:athena` |
| Deepgram | Odysseus | Calm, professional male | `en-US` | `deepgram/aura-2:odysseus` |
| Deepgram | Theia | Expressive, polite female | `en-AU` | `deepgram/aura-2:theia` |
| Fish Audio | Adrian | Friendly, casual American male | `en-US` | `fishaudio/s2.1-pro:bf322df2096a46f18c579d0baa36f41d` |
| Fish Audio | Ethan | A curious explainer. | `en-US` | `fishaudio/s2.1-pro:536d3a5e000945adb7038665781a4aca` |
| Fish Audio | Hannah | A conversational specialist. | `en-US` | `fishaudio/s2.1-pro:9a9cf47702da476aa4629e2506d4a857` |
| Fish Audio | Jordan | A motivational speaker. | `en-US` | `fishaudio/s2.1-pro:79d0bd3e4e5444b18f7b6d89b5927bf1` |
| Fish Audio | Laura | A confident female narrator. | `en-US` | `fishaudio/s2.1-pro:e3cd384158934cc9a01029cd7d278634` |
| Fish Audio | Sarah | An engaged speaker. | `en-US` | `fishaudio/s2.1-pro:933563129e564b19a115bedd57b7406a` |
| Fish Audio | Selene | A meditative female voice. | `en-US` | `fishaudio/s2.1-pro:b347db033a6549378b48d00acb0d06cd` |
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
| Rime | Astra | Chipper, upbeat American female | `en-US` | `rime/coda:astra` |
| Rime | Celeste | Chill Gen-Z American female | `en-US` | `rime/coda:celeste` |
| Rime | Luna | Chill but excitable American female | `en-US` | `rime/coda:luna` |
| Inworld | Ashley | Warm, natural American female | `en-US` | `inworld/inworld-tts-2:Ashley` |
| Inworld | Diego | Soothing, gentle Mexican male | `es-MX` | `inworld/inworld-tts-2:Diego ` |
| Inworld | Edward | Fast-talking, emphatic American male | `en-US` | `inworld/inworld-tts-2:Edward` |
| Inworld | Olivia | Upbeat, friendly British female | `en-GB` | `inworld/inworld-tts-2:Olivia` |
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

## Plugins

The LiveKit Agents framework includes open source [plugins](https://docs.livekit.io/agents/models.md#plugins) for a wide range of TTS providers. Use a plugin when you need provider-specific features not available through Inference, want to manage billing directly, or need a provider not currently in Inference. Plugins require your own API key and account.

| Provider | Python | Node.js |
| -------- | ------ | ------- |
| [Amazon Polly](https://docs.livekit.io/agents/models/tts/aws.md) | ✓ | — |
| [AssemblyAI](https://docs.livekit.io/agents/models/tts/assemblyai.md) | ✓ | ✓ |
| [AsyncAI](https://docs.livekit.io/agents/models/tts/asyncai.md) | ✓ | — |
| [Azure AI Speech](https://docs.livekit.io/agents/models/tts/azure.md) | ✓ | — |
| [Azure OpenAI](https://docs.livekit.io/agents/models/tts/azure-openai.md) | ✓ | — |
| [Baseten](https://docs.livekit.io/agents/models/tts/baseten.md) | ✓ | — |
| [Bland](https://docs.livekit.io/agents/models/tts/bland.md) | ✓ | — |
| [Camb.ai](https://docs.livekit.io/agents/models/tts/cambai.md) | ✓ | — |
| [Cartesia](https://docs.livekit.io/agents/models/tts/cartesia.md) | ✓ | ✓ |
| [Deepgram](https://docs.livekit.io/agents/models/tts/deepgram.md) | ✓ | ✓ |
| [ElevenLabs](https://docs.livekit.io/agents/models/tts/elevenlabs.md) | ✓ | ✓ |
| [Finesse](https://docs.livekit.io/agents/models/tts/finesse.md) | ✓ | — |
| [Fish Audio](https://docs.livekit.io/agents/models/tts/fishaudio.md) | ✓ | ✓ |
| [Gemini](https://docs.livekit.io/agents/models/tts/gemini.md) | ✓ | — |
| [Gnani](https://docs.livekit.io/agents/models/tts/gnani.md) | ✓ | — |
| [Google Cloud](https://docs.livekit.io/agents/models/tts/google.md) | ✓ | — |
| [Gradium](https://docs.livekit.io/agents/models/tts/gradium.md) | ✓ | — |
| [Groq](https://docs.livekit.io/agents/models/tts/groq.md) | ✓ | — |
| [Inworld](https://docs.livekit.io/agents/models/tts/inworld.md) | ✓ | ✓ |
| [Kokoro](https://docs.livekit.io/agents/models/tts/kokoro.md) | ✓ | — |
| [LMNT](https://docs.livekit.io/agents/models/tts/lmnt.md) | ✓ | — |
| [Lokutor](https://docs.livekit.io/agents/models/tts/lokutor.md) | ✓ | — |
| [Microsoft AI](https://docs.livekit.io/agents/models/tts/microsoft-ai.md) | ✓ | — |
| [MiniMax](https://docs.livekit.io/agents/models/tts/minimax.md) | ✓ | — |
| [Mistral AI](https://docs.livekit.io/agents/models/tts/mistralai.md) | ✓ | ✓ |
| [Murf AI](https://docs.livekit.io/agents/models/tts/murf.md) | ✓ | — |
| [Neuphonic](https://docs.livekit.io/agents/models/tts/neuphonic.md) | ✓ | ✓ |
| [Nvidia](https://docs.livekit.io/agents/models/tts/nvidia.md) | ✓ | — |
| [OpenAI](https://docs.livekit.io/agents/models/tts/openai.md) | ✓ | ✓ |
| [Resemble AI](https://docs.livekit.io/agents/models/tts/resemble.md) | ✓ | ✓ |
| [Respeecher](https://docs.livekit.io/agents/models/tts/respeecher.md) | ✓ | — |
| [Rime](https://docs.livekit.io/agents/models/tts/rime.md) | ✓ | ✓ |
| [Sarvam](https://docs.livekit.io/agents/models/tts/sarvam.md) | ✓ | ✓ |
| [Simplismart](https://docs.livekit.io/agents/models/tts/simplismart.md) | ✓ | — |
| [Smallest AI](https://docs.livekit.io/agents/models/tts/smallestai.md) | ✓ | — |
| [Soniox](https://docs.livekit.io/agents/models/tts/soniox.md) | ✓ | ✓ |
| [SpaceXAI](https://docs.livekit.io/agents/models/tts/spacexai.md) | ✓ | — |
| [Speechify](https://docs.livekit.io/agents/models/tts/speechify.md) | ✓ | ✓ |
| [Speechmatics](https://docs.livekit.io/agents/models/tts/speechmatics.md) | ✓ | — |
| [Spitch](https://docs.livekit.io/agents/models/tts/spitch.md) | ✓ | — |
| [Vakyam](https://docs.livekit.io/agents/models/tts/vakyam.md) | ✓ | — |
| [Zoom](https://docs.livekit.io/agents/models/tts/zoom.md) | ✓ | — |
| [SLNG (deprecated)](https://docs.livekit.io/agents/models/tts/slng.md) | ✓ | — |

Have another provider in mind? LiveKit is open source and welcomes [new plugin contributions](https://docs.livekit.io/agents/models/contributing.md).

## TTS Usage

To set up TTS in an `AgentSession`, provide a descriptor with both the desired model and voice. LiveKit Inference manages the connection to the model automatically. Consult the [Suggested voices](#voices) list for suggested voices, or view the model reference for more voices.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="fa4c9eb3dccc4806b382b40d61c6b10a",
        language="en",
    ),
    # ... llm, stt, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "fishaudio/s3-pro",
        voice: "fa4c9eb3dccc4806b382b40d61c6b10a",
        language: "en",
    }),
    // ... llm, stt, etc.
})

```

### Additional parameters

More configuration options, such as custom pronunciation, are available for each model. To set additional parameters, use the `TTS` class from the `inference` module. Consult each model reference for examples and available parameters.

### Fallback

To keep your agent speaking when a TTS provider fails, configure backup models. With LiveKit Inference, set the `fallback` parameter on `inference.TTS`. With plugins, wrap your TTS instances in `tts.FallbackAdapter`. To learn more, see [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies.md).

### Language codes

All TTS plugins and LiveKit Inference use the `LanguageCode` type for the `language` parameter. `LanguageCode` accepts any common language format and normalizes it automatically to [BCP-47](https://www.rfc-editor.org/info/bcp47). You don't need to look up the specific format each provider expects — pass any of the following and the framework handles the conversion:

- ISO 639-1: `"en"`, `"es"`, `"fr"`
- BCP-47 with region: `"en-US"`, `"zh-Hans-CN"`
- ISO 639-3: `"eng"`, `"spa"`
- Language names: `"english"`, `"spanish"`
- Underscored variants: `"en_us"` (normalized to `"en-US"`)

For example, all of the following are equivalent:

**Python**:

```python
from livekit.agents import LanguageCode

LanguageCode("english")  # → "en"
LanguageCode("eng")      # → "en"
LanguageCode("en")       # → "en"
LanguageCode("en-US")    # → "en-US"
LanguageCode("en_us")    # → "en-US"

```

`LanguageCode` is a `str` subclass, so you can use it anywhere a string is expected. It also provides properties for extracting parts of the code:

- `.language`: Base ISO 639-1 code (e.g., `"en"` from `"en-US"`).
- `.region`: Region subtag, if present (e.g., `"US"` from `"en-US"`).
- `.iso`: ISO 639-1 tag with region (e.g., `"zh-CN"` from `"cmn-Hans-CN"`).

---

**Node.js**:

```typescript
import { normalizeLanguage } from '@livekit/agents';

normalizeLanguage("english")  // → "en"
normalizeLanguage("eng")      // → "en"
normalizeLanguage("en")       // → "en"
normalizeLanguage("en-US")    // → "en-US"
normalizeLanguage("en_us")    // → "en-US"

```

In Node.js, `LanguageCode` is a branded `string` type. Use `normalizeLanguage()` to convert a plain string to a `LanguageCode`, and the standalone helper functions to extract parts of the code:

- `getBaseLanguage(lang)`: Base ISO 639-1 code (e.g., `"en"` from `"en-US"`).
- `getLanguageRegion(lang)`: Region subtag, if present (e.g., `"US"` from `"en-US"`).
- `getIsoLanguage(lang)`: ISO 639-1 tag with region (e.g., `"zh-CN"` from `"cmn-Hans-CN"`).

### Custom TTS

To create an entirely custom TTS, implement the [TTS node](https://docs.livekit.io/agents/build/nodes.md#tts_node) in your agent.

### Standalone TTS

You can use a `TTS` instance as a standalone component by creating a stream. Use `push_text` to add text to the stream, and then consume a stream of `SynthesizedAudio` to publish as [realtime audio](https://docs.livekit.io/transport/media.md) to another participant.

Here is an example of a standalone TTS app:

** Filename: `agent.py`**

```python
import asyncio
from livekit import agents, rtc
from livekit.agents import AgentServer
from livekit.agents.tts import SynthesizedAudio
from livekit.plugins import cartesia
from typing import AsyncIterable


server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    text_stream: AsyncIterable[str] = ... # you need to provide a stream of text
    audio_source = rtc.AudioSource(44100, 1)

    track = rtc.LocalAudioTrack.create_audio_track("agent-audio", audio_source)
    await ctx.room.local_participant.publish_track(track)

    tts = cartesia.TTS(model="sonic-english")
    tts_stream = tts.stream()

    # create a task to consume and publish audio frames
    asyncio.create_task(send_audio(tts_stream))

    # push text into the stream, TTS stream will emit audio frames along with events
    # indicating sentence (or segment) boundaries.
    async for text in text_stream:
        tts_stream.push_text(text)
    tts_stream.end_input()

    async def send_audio(audio_stream: AsyncIterable[SynthesizedAudio]):
        async for a in audio_stream:
            await audio_source.capture_frame(a.audio.frame)

if __name__ == "__main__":
    agents.cli.run_app(server)

```

## Additional resources

The following resources cover related topics that may be useful for your application.

- **[Agent speech docs](https://docs.livekit.io/agents/build/audio.md)**: Explore the speech capabilities and features of LiveKit Agents.

- **[Pipeline nodes](https://docs.livekit.io/agents/build/nodes.md)**: Learn how to customize the behavior of your agent by overriding nodes in the voice pipeline.

- **[Inference pricing](https://livekit.com/pricing/inference#tts)**: The latest pricing information for TTS models in LiveKit Inference.
