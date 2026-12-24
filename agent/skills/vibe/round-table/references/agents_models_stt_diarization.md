LiveKit docs › Build Agents › Models › STT › Capabilities › Speaker diarization

---

# Speaker diarization

> Tell speakers apart when several people talk into one microphone, and focus your agent on the primary speaker.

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

This document was rendered at 2026-12-24T14:31:39.833Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/stt/diarization.md](https://docs.livekit.io/agents/models/stt/diarization.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).