
## Expressive mode

## Overview

Expressive mode lets the LLM control how your agent _sounds_, not only what it says. Turn it on with a single flag and the framework tells the LLM which delivery tags the active TTS understands, so it adds emotion, pacing, and non-verbal sounds like breaths or laughs inline with its reply. LiveKit renders those tags through the TTS and strips them from the transcript, so the effect lands in the audio while your chat UI stays clean.

The goal is _appropriate_ emotion, not maximum emotion: the agent matches the register of the moment, brightening at good news and easing off at bad. It runs on [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), works with any LLM, and keeps improving as the underlying TTS models do.

### Try it out

Give the agent good news or bad news and hear its delivery shift to match. Toggle expressive mode off for the flat version, or switch voices to compare.

> ℹ️ **Pipeline agents only**
> 
> Expressive mode applies to STT-LLM-TTS pipeline agents. It does not apply to realtime (speech-to-speech) models, which handle expressive delivery natively.

### How it works

Expressive mode is a translation layer between your LLM and your TTS. When it's on, the framework:

1. **Injects the provider's markup guide** into the LLM prompt, so the model emits inline delivery tags for emotion, pacing, and non-verbal sounds, chosen from the conversation.
2. **Normalizes and converts the markup** into the provider's native dialect, fixing common mistakes like a tag that isn't self-closed before it reaches the TTS.
3. **Batches sentences into larger chunks** before synthesis, so the TTS keeps a consistent emotion across the turn instead of resetting each sentence.
4. **Strips the tags from the transcript**, so users and chat history see clean text while the TTS receives the marked-up version.

The active provider determines the available delivery tags, so switching providers changes them automatically.

### Supported providers

Expressive mode requires an `inference.TTS` whose model declares a markup dialect. The following providers support it, and each provider's page describes what its delivery covers:

| Provider | Model IDs |
| -------- | --------- |
| [Cartesia](https://docs.livekit.io/agents/models/tts/cartesia.md#expressive-mode) | `cartesia/sonic-3`, `cartesia/sonic-3-latest`, `cartesia/sonic-3.5`, `cartesia/sonic-3.6`, `cartesia/sonic-latest` |
| [Fish Audio](https://docs.livekit.io/agents/models/tts/fishaudio.md#expressive-mode) | `fishaudio/drama-3`, `fishaudio/s2-pro`, `fishaudio/s2.1-pro`, `fishaudio/s3-pro` |
| [Gemini](https://docs.livekit.io/agents/models/tts/gemini.md#expressive-mode) | `google/gemini-3.8-flash-lite-tts`, `google/gemini-3.8-flash-tts` |
| [Inworld](https://docs.livekit.io/agents/models/tts/inworld.md#expressive-mode) | `inworld/inworld-tts-2` |
| [SpaceXAI](https://docs.livekit.io/agents/models/tts/spacexai.md#expressive-mode) | `xai/tts-1` |

[Fallback models](https://docs.livekit.io/agents/logic/fallback-strategies.md#inference-expressive) may ignore expressive tags or read them aloud.

## Enable expressive mode

Set `expressive=True` on your `AgentSession`. Expressive mode runs on LiveKit Inference, so your `tts` must be an `inference.TTS` from a [supported provider](#supported-providers). It stays off for any unsupported provider.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    llm=inference.LLM(model="google/gemma-4-31b-it"),
    tts=inference.TTS(model="fishaudio/s3-pro", voice="b347db033a6549378b48d00acb0d06cd"),
    expressive=True,
    # ... vad, turn_detection
)

```

---

**Node.js**:

```typescript
import { voice, inference } from '@livekit/agents';

const session = new voice.AgentSession({
  stt: new inference.STT({ model: 'assemblyai/assemblyai-stt-3-7-realtime-agent' }),
  llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
  tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'b347db033a6549378b48d00acb0d06cd' }),
  expressive: true,
  // ... vad, turnDetection
});

```

That's the whole setup. Your prompt still owns _what_ the agent says, while expressive mode owns _how_ it sounds, so keep delivery instructions out of your prompt and let expressive mode handle them.

## Customization

Setting `expressive=True` lets the agent use the provider's full range of expression, chosen to fit the conversation. To narrow or extend that range, pass an `ExpressiveOptions` dictionary instead of `True`. There are two controls: `speech_steering` for delivery and non-verbal sounds, and custom prompt instructions for editing what the LLM is told directly.

### Steer delivery and sounds

Use `speech_steering` to adjust delivery and non-verbal sounds:

**Python**:

```python
session = AgentSession(
    # ... stt, llm, tts
    expressive={
        "speech_steering": {
            "disfluencies": False,
            "nonverbal_sounds": {"laughing": False},
            "pace": "slow",
        },
    },
)

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
  // ... stt, llm, tts
  expressive: {
    speechSteering: {
      disfluencies: false,
      nonverbalSounds: { laughing: false },
      pace: 'slow',
    },
  },
});

```

The LLM already matches its delivery to the moment, so most keys are opt-out: set `disfluencies` or `nonverbal_sounds` only to take an option away. `pace` sets the overall rate.

In Node.js, `speech_steering` and `nonverbal_sounds` are camelCase (`speechSteering`, `nonverbalSounds`).

`speech_steering` accepts:

- **`disfluencies`** _(bool)_ (optional): Whether the agent can use filler words such as "um" and "uh". On by default. Set `False` to opt out.

- **`nonverbal_sounds`** _(bool | NonverbalOptions)_ (optional): Which non-verbal sounds the agent can make. `True`, or omitting the key, keeps the provider's full set. `False` disables all of them. A dictionary toggles individual categories, and omitted categories stay on: `laughing`, `breathing`, `sighing`, `crying`, `vocalizing` (humming or sung delivery), `mouth_sounds` (tsk, tongue-click, lip-smack), and `reflex_sounds` (cough, throat-clear, yawn). Each provider renders only the sounds it supports.

- **`pace`** _(string)_ (optional): Overall speaking rate. Set to `slow`, `normal`, or `fast`.

### Customize the prompt

For full control, `ExpressiveOptions` also accepts `tts_instructions_append` (`ttsInstructionsAppend` in Node.js) to add your own rules to the default markup guide, or `tts_instructions_template` (`ttsInstructionsTemplate` in Node.js) to replace it entirely:

**Python**:

```python
session = AgentSession(
    # ... stt, llm, tts
    expressive={
        "tts_instructions_append": "Keep laughter rare, and never sound sarcastic.",
    },
)

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
  // ... stt, llm, tts
  expressive: {
    ttsInstructionsAppend: 'Keep laughter rare, and never sound sarcastic.',
  },
});

```

## Read the mood in your frontend

If your app shows the agent's state, like a visualizer or a mood indicator, expressive mode hands the frontend the current mood alongside the transcript. The agent normalizes each delivery to one of eleven moods before publishing it, so you switch on a fixed set rather than free-form text.

### Using the useAgentExpression hook

In React, the `useAgentExpression` hook returns the current `mood` and the provider's raw `expression` text behind it:

```tsx
import { useAgentExpression } from '@livekit/components-react';

function MoodBadge() {
  const { mood, expression } = useAgentExpression();
  return <span>{mood ?? 'neutral'}</span>;
}

```

`mood` is one of eleven fixed values, so you can switch on it. An unrecognized label falls back to `calm`, and the mood clears two agent turns after the last expression. `expression` is the provider's own wording, best for display rather than switching on.

To drive an audio visualizer's color from the mood, see [Expressive Agents](https://docs.livekit.io/frontends/agents-ui/audio-visualizer/expression.md).

### Reading the attribute directly

When you're not using the React hook (for example, a plain JavaScript or non-React client), read the `lk.expression` attribute directly from the text stream. One value is published per segment, on both the opening and closing header, so it's available as soon as the agent starts speaking.

Reading an incoming stream can fail partway through, so the handler catches the failure. For the full list of causes, see [Error handling](https://docs.livekit.io/transport/data/text-streams.md#error-handling).

```typescript
room.registerTextStreamHandler('lk.transcription', async (reader, participant) => {
  const expression = reader.info.attributes?.['lk.expression'];
  if (expression) {
    // e.g. { expression: 'excited', mood: 'excited' }
    const { mood } = JSON.parse(expression);
    updateMoodIndicator(mood);
  }

  try {
    for await (const chunk of reader) {
      appendTranscript(chunk); // clean, tag-free text
    }
  } catch (error) {
    // A read can fail partway through, for example if the sender aborts the
    // stream or this client fully reconnects.
    console.error('Failed to read transcription stream:', error);
  }
});

```

Fish Audio, Inworld, Cartesia, and Gemini all publish `lk.expression`. SpaceXAI steers delivery through prosody and sound tags only, so its speech is expressive but it publishes no expression.

## Additional resources

- **[Voice realism](https://docs.livekit.io/agents/start/prompting.md#voice-realism)**: Shape delivery by hand with prompting techniques that work on any provider.

- **[Audio customization](https://docs.livekit.io/agents/multimodality/audio/customization.md)**: Customize pronunciation, adjust speech volume, and cache TTS responses.

- **[Prompting voice agents to sound more realistic](https://livekit.com/blog/prompting-voice-agents-to-sound-more-realistic)**: Tips for using emotion tagging and prompt design to make voice agents sound natural.

---

#### Realtime

---

## Realtime models overview

## Overview

Realtime models are capable of consuming and producing speech directly, bypassing the need for a voice pipeline with speech-to-text and text-to-speech components. They can be better at understanding the emotional context of input speech, as well as other verbal cues that may not translate well to text transcription. Additionally, the generated speech can include similar emotional aspects and other improvements over what a text-to-speech model can produce.

You can also use supported realtime models in tandem with a [TTS](https://docs.livekit.io/agents/models/tts.md) instance of your choice, to gain the benefits of realtime speech comprehension while maintaining complete control over speech output.

You can choose a realtime model served through LiveKit Inference, included with LiveKit Cloud. With LiveKit Inference, you use your LiveKit Cloud credentials instead of a provider API key, and LiveKit Cloud bills you for usage. Use a plugin instead if you prefer to manage your own billing, or need access to a provider not currently available through LiveKit Inference.

### Turn-based and full-duplex models

Realtime models are either turn-based or full-duplex:

- **Turn-based**: The model waits for the user to finish speaking, then responds. Most realtime models work this way, including the [OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md).
- **Full-duplex**: The model listens and speaks at the same time, and decides when each turn starts and stops. [OpenAI GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md) and [Gemini Live Duplex 1](https://docs.livekit.io/agents/models/realtime/gemini.md#gemini-live-duplex-1) are full-duplex models.

Choose a full-duplex model when natural conversational flow matters most. It handles overlapping speech and backchannels more naturally than a turn-based model. Choose a turn-based model, such as the OpenAI Realtime API, when you want to configure turn detection yourself or pair the model with a separate TTS in a [realtime hybrid architecture](#separate-tts). Full-duplex models don't support either.

Full-duplex models work differently from turn-based models in several ways. For details, see [Full-duplex models](#duplex-models).

### LiveKit Inference

The following table lists the realtime models available through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime). Refer to the guide for each provider for more details on additional configuration options.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

#### [Fish Audio Realtime](https://docs.livekit.io/agents/models/realtime/fishaudio.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Realtime 1 Mini | `fishaudio/realtime-1-mini` | Turn-based |  |

#### [Gemini Live API](https://docs.livekit.io/agents/models/realtime/gemini.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Gemini 3.8 Live | `google/gemini-3.8-live` | Turn-based | ✓ |
| Gemini 3.8 Live Extended Thinking | `google/gemini-3.8-live-extended-thinking` | Turn-based |  |
| Gemini 4 Live | `google/gemini-4-live` | Turn-based |  |
| Gemini Live 1 | `google/gemini-live-1` | Turn-based |  |
| Gemini Live Duplex 1 | `google/gemini-live-duplex-1` | Full-duplex |  |

#### [Meta Muse Realtime Voice](https://docs.livekit.io/agents/models/realtime/meta.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Muse Realtime Voice 1.0 | `meta/muse-realtime-voice-1.0` | Turn-based |  |

#### [OpenAI GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| GPT-Live 1.1 | `openai/gpt-live-1.1` | Full-duplex |  |
| GPT-Live 1 | `openai/gpt-live-1` **DEPRECATED** (retires June 1, 2027; use `openai/gpt-live-1.1`) | Full-duplex | ✓ |

#### [OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| GPT Realtime 2.1 | `openai/gpt-realtime-2.1` | Turn-based | ✓ |
| GPT Realtime 2.1 mini | `openai/gpt-realtime-2.1-mini` | Turn-based | ✓ |

#### [Rime Prism](https://docs.livekit.io/agents/models/realtime/rime.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Prism | `rime/prism` | Turn-based |  |

#### [SpaceXAI Grok Voice Agent API](https://docs.livekit.io/agents/models/realtime/spacexai.md)

| Model name | Model ID | Type | EU endpoint |
| ---------- | -------- | ---- | ------ |
| Grok Voice 3.0 | `xai/grok-voice-3.0` | Turn-based |  |

### Plugins

The LiveKit Agents framework also includes plugins for popular realtime models. Plugins require authentication with the provider yourself, usually with an API key, and you manage your own billing. The following table lists the available realtime model providers, along with their availability for Python or Node.js.

| Provider | Python | Node.js |
| -------- | ------ | ------- |
| [Amazon Nova Sonic](https://docs.livekit.io/agents/models/realtime/nova-sonic.md) | ✓ | — |
| [Azure OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/azure-openai.md) | ✓ | ✓ |
| [Fish Audio Realtime](https://docs.livekit.io/agents/models/realtime/fishaudio.md) | ✓ | ✓ |
| [Gemini Live API](https://docs.livekit.io/agents/models/realtime/gemini.md) | ✓ | ✓ |
| [Meta Muse Realtime Voice](https://docs.livekit.io/agents/models/realtime/meta.md) | ✓ | — |
| [NVIDIA PersonaPlex](https://docs.livekit.io/agents/models/realtime/personaplex.md) | ✓ | — |
| [OpenAI GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md) | ✓ | ✓ |
| [OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md) | ✓ | ✓ |
| [Phonic Speech-to-speech](https://docs.livekit.io/agents/models/realtime/phonic.md) | ✓ | ✓ |
| [Rime Prism](https://docs.livekit.io/agents/models/realtime/rime.md) | ✓ | — |
| [SpaceXAI Grok Voice Agent API](https://docs.livekit.io/agents/models/realtime/spacexai.md) | ✓ | ✓ |
| [ThunderPhone](https://docs.livekit.io/agents/models/realtime/thunderphone.md) | ✓ | — |
| [Ultravox Realtime](https://docs.livekit.io/agents/models/realtime/ultravox.md) | ✓ | — |
| [Zoom Voice Agent](https://docs.livekit.io/agents/models/realtime/zoom.md) | ✓ | — |

LiveKit is open source and welcomes [new plugin contributions](https://docs.livekit.io/agents/models/contributing.md).

## Usage

To set up a realtime model in an `AgentSession`, pass a realtime model instance to the `llm` argument, in place of an [LLM instance](https://docs.livekit.io/agents/models/llm.md).

### LiveKit Inference usage

With LiveKit Inference, use the `RealtimeModel` class from the `inference` module. Consult the [models list](#inference) for available models.

** Filename: `agent.py`**

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="openai/gpt-realtime-2.1"),
)

```

** Filename: `agent.ts`**

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.RealtimeModel({ model: "openai/gpt-realtime-2.1" }),
});

```

### Plugin usage

Realtime model plugins have a constructor method to create a model instance. You can pass this instance directly to an `AgentSession` or `Agent` in its constructor.

The following example uses [OpenAI GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md). For the equivalent with another provider, see the provider's plugin page.

** Filename: `agent.py`**

```python
from livekit.agents import AgentSession
from livekit.plugins import openai

session = AgentSession(
    llm=openai.realtime.GPTLiveModel(voice="marin")
)

```

** Filename: `agent.ts`**

```typescript
import voice from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: new openai.realtime.GPTLiveModel({ voice: 'marin' })
});

```

For additional information about installing and using plugins, see the [plugins overview](https://docs.livekit.io/agents/models.md#plugins).

### Separate TTS configuration

To use a realtime model with a different [TTS instance](https://docs.livekit.io/agents/models/tts.md), configure the realtime model to use a text-only response modality and include a TTS instance in your `AgentSession` configuration. In this setup, the realtime model doesn't generate audio; all speech synthesis is handled by the configured TTS.

This is commonly referred to as a realtime hybrid architecture (or informally as a half-cascade or half-duplex pipeline). Use it when you want both realtime speech understanding and full control over what your agent says. A realtime hybrid architecture has the following strengths:

- **Realtime speech comprehension**: The realtime model still hears prosody and emotional cues in user speech.
- **Output control**: A separate TTS lets you speak exact scripts and choose any voice your TTS provider supports.

The tradeoff is that you configure and operate both a realtime model and a TTS, so the setup is closer to a pipeline than a pure realtime agent.

**LiveKit Inference**:

** Filename: `agent.py`**

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="openai/gpt-realtime-2.1", modalities=["text"]),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a", # Or other TTS instance of your choice
)

```

** Filename: `agent.ts`**

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'openai/gpt-realtime-2.1', modalities: ['text'] }),
  tts: 'fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a', // Or other TTS instance of your choice
});

```

---

**Plugin**:

** Filename: `agent.py`**

```python
session = AgentSession(
    llm=openai.realtime.RealtimeModel(modalities=["text"]), # Or other realtime model plugin
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a" # Or other TTS instance of your choice
)

```

** Filename: `agent.ts`**

```typescript
const session = new voice.AgentSession({
   llm: new openai.realtime.RealtimeModel({ modalities: ["text"] }), // Or other realtime model plugin
   tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a" // Or other TTS instance of your choice
});

```

This feature requires realtime model support for a text-only response modality. Visit the relevant provider page for details about supported features.

## Full-duplex models

To use a [full-duplex model](#realtime-model-types), pass it to the `llm` argument of `AgentSession` or `Agent`. The rest of your agent code doesn't change. For the full API, see the [`llm` module reference](https://docs.livekit.io/reference/python/livekit/agents/llm/index.html#livekit.agents.llm.DuplexModel) for Python.

### Behavior differences

The following table describes how an agent behaves when it uses a full-duplex model:

| Feature | Behavior with a full-duplex model |
| --- | --- |
| Interruptions | When the user interrupts, LiveKit Agents can stop the agent's audio, but the model continues to speak until it stops on its own. |
| Transcripts | Conversation items arrive after the audio they describe. LiveKit Agents calculates turn boundaries from the audio because the model's output is continuous, silence included. |
| Scripted speech | The agent can't speak a script word for word. `session.say()` works only if you add a [TTS](https://docs.livekit.io/agents/models/tts.md) to the `AgentSession`, and the model can speak at the same time as the TTS. For exact wording, use an [STT-LLM-TTS pipeline](https://docs.livekit.io/agents/models/pipelines.md). |
| Chat context | After the session starts, the model gets only new chat items. If you change or delete an item, LiveKit Agents logs a warning and the model keeps the original. |
| `generate_reply()` | Works only if the provider supports it. The model's next speech is the reply. If the provider doesn't support it, or the model doesn't start to speak within 10 seconds, the reply fails with a `RealtimeError`. |
| Testing | Text simulations aren't available. Use `lk agent simulate audio` to [test](https://docs.livekit.io/testing/simulations.md) the agent. |

### Access the duplex session

`AgentSession` uses only the methods and events that all realtime models share. To use a provider-specific feature, such as the GPT-Live `append_thinking()` method or `delegation_created` event, get the provider's session from the `Agent.duplex_session` property in Python or `Agent.duplexSession` in Node.js.

The property raises an error if the agent isn't running or its model isn't a full-duplex model. In Node.js, the property has the base `DuplexSession` type, so check that it's an instance of the plugin's session class before you call a provider method.

The following example uses a method from the [GPT-Live](https://docs.livekit.io/agents/models/realtime/gpt-live.md#conversation-context) session. Other providers have different methods.

**Python**:

```python
from livekit.agents import Agent
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant.",
            llm=openai.realtime.GPTLiveModel(),
        )

    async def on_enter(self) -> None:
        # append_thinking is a GPT-Live method, not part of DuplexSession
        self.duplex_session.append_thinking("The caller is a Priority Plus member.")

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant.',
      llm: new openai.realtime.GPTLiveModel(),
    });
  }

  async onEnter(): Promise<void> {
    // appendThinking is a GPT-Live method, not part of DuplexSession
    const live = this.duplexSession;
    if (!(live instanceof openai.realtime.GPTLiveSession)) {
      throw new Error('Expected GPTLiveSession');
    }
    live.appendThinking('The caller is a Priority Plus member.');
  }
}

```

## Considerations and limitations

Realtime models bring great benefits due to their wider range of audio understanding and expressive output. However, they also have some limitations and considerations to keep in mind. For a side-by-side comparison of all pipeline types, see [Pipeline types](https://docs.livekit.io/agents/models/pipelines.md).

### Turn detection and VAD

In general, LiveKit recommends using the built-in turn detection capabilities of the realtime model whenever possible. Accurate turn detection relies on both VAD and context gained from realtime speech-to-text, which, as discussed in the following section, isn't available with realtime models. If you need to use the LiveKit [turn detector model](https://docs.livekit.io/agents/logic/turns/turn-detector.md), you must also add a separate STT plugin to provide the necessary interim transcripts.

### Delayed transcription

Realtime models don't provide interim transcription results, and in general the user input transcriptions can be considerably delayed and often arrive after the agent's response. If you need realtime transcriptions, you should consider an STT-LLM-TTS pipeline or add a separate STT plugin for realtime transcription.

### Scripted speech output

Realtime models don't offer a method to directly generate speech from a text script, such as with the `say` method. You can produce a response with `generate_reply(instructions='...')` and include specific instructions but the output isn't guaranteed to precisely follow any provided script. If your application requires the use of specific scripts, consider using the model [with a separate TTS instance](#separate-tts) instead. Full-duplex models don't support this setup. See [Full-duplex models](#duplex-models) for more information.

### Loading conversation history

Current models only support loading call history in text format. This limits their ability to interpret emotional context and other verbal cues that may not translate well to text transcription. Additionally, the OpenAI Realtime API becomes more likely to respond in text only after loading extensive history, even if configured to use speech. For OpenAI, it's recommended that you use a [separate TTS instance](#separate-tts) if you need to load conversation history.
