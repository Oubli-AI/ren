LiveKit docs › Build Agents › Models › TTS › Capabilities › Expressive mode

---

# Expressive mode

> Add emotion, pacing, and non-verbal sounds to your agent's speech automatically.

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

This document was rendered at 2026-12-24T14:31:41.526Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/tts/expressive.md](https://docs.livekit.io/agents/models/tts/expressive.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).