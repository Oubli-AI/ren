LiveKit docs › Build Agents › Partner spotlight › SpaceXAI › Overview

---

# SpaceXAI and LiveKit

> Build voice AI apps with Grok and LiveKit Agents.

- **[Grok Voice Agent API playground](https://grok.livekit.io/)**: Play with the Grok Voice Agent API in this LiveKit-powered playground

## Overview

SpaceXAI's Grok models are available in LiveKit Agents through LiveKit Inference and the SpaceXAI plugin. With [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), your agent runs on LiveKit's infrastructure to minimize latency. No separate provider API key is required, and usage and rate limits are managed through LiveKit Cloud. Use the plugin instead if you want to manage your own billing and rate limits.

### Try it out

Talk to a patient intake agent running entirely on Grok. It takes a caller through a front-desk conversation at a family medicine practice: describing a symptom, routing new versus returning patients, offering appointment times, and handling a change of mind about scheduling.

**[Talk to the patient intake agent](https://xai.livekit.space/)** (live in-page demo, not available in text).

## SpaceXAI ecosystem support

LiveKit Agents supports the following [SpaceXAI](https://console.x.ai/) models and APIs:

- **[Grok Models](https://docs.livekit.io/agents/models/llm/spacexai.md)**: A family of state-of-the-art, high-performance LLMs.
- **[Grok Text to Speech API](https://docs.livekit.io/agents/models/tts/spacexai.md)**: A text-to-speech model delivering natural, expressive voices.
- **[Grok Speech to Text API](https://docs.livekit.io/agents/models/stt/spacexai.md)**: A speech-to-text model enabling low-latency, accurate transcriptions.
- **[Grok Voice Agent API](https://docs.livekit.io/agents/models/realtime/spacexai.md)**: A turn-based speech-to-speech realtime model, API compatible with OpenAI's Realtime API. It's available through LiveKit Inference and the SpaceXAI plugin.

## Getting started

Use the Voice AI quickstart to build a voice AI app with Grok.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Build your first voice AI app with Grok.

## LiveKit Inference

Set each stage of your `AgentSession` to a Grok model ID. To use a realtime model instead, pass it to the `llm` argument and omit the STT and TTS. To learn more, see [Grok Voice Agent API](https://docs.livekit.io/agents/models/realtime/spacexai.md#inference).

| Stage | Model ID |
| --- | --- |
| Speech-to-text | `xai/stt-2` |
| Language model | `xai/grok-4.20-0309-non-reasoning` |
| Text-to-speech | `xai/tts-1` |
| Realtime model | `xai/grok-voice-3.0` |

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(model="xai/stt-2", language="en"),
    llm=inference.LLM(model="xai/grok-4.20-0309-non-reasoning"),
    tts=inference.TTS(model="xai/tts-1", voice="carina"),
    expressive=True,
    # ... vad, turn_handling
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  stt: new inference.STT({ model: 'xai/stt-2', language: 'en' }),
  llm: new inference.LLM({ model: 'xai/grok-4.20-0309-non-reasoning' }),
  tts: new inference.TTS({ model: 'xai/tts-1', voice: 'carina' }),
  expressive: true,
  // ... vad, turnHandling
});

```

### Expressive delivery

[Expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md#overview) works with `xai/tts-1`, so the LLM adds pacing and non-verbal delivery inline without any prompt changes.

SpaceXAI's expressive delivery comes from prosody, non-verbal sounds, and pauses rather than a mood label, so it doesn't publish an `lk.expression` value and can't drive the [mood UI](https://docs.livekit.io/agents/models/tts/expressive.md#expression-attribute). See [SpaceXAI TTS](https://docs.livekit.io/agents/models/tts/spacexai.md#expressive-mode).

### Voices

The full SpaceXAI voice roster is available through Inference. For professional and clinical scenarios, `rigel` is precise and professional, `celeste` is compassionate and confident, and `carina` is soft and empathetic. See [SpaceXAI TTS](https://docs.livekit.io/agents/models/tts/spacexai.md#voices) for the complete list.

### Zero data retention

Traffic through LiveKit Inference to SpaceXAI runs under [zero data retention](https://docs.livekit.io/agents/models/inference.md#zero-data-retention). Your prompts, audio, and model outputs pass through only to generate a response, and neither LiveKit nor SpaceXAI logs, stores, or trains on your data.

## LiveKit Agents overview

LiveKit Agents is an open source framework for building realtime AI apps in Python and Node.js. It supports complex voice AI [workflows](https://docs.livekit.io/agents/logic/workflows.md) with multiple agents and discrete processing steps, and includes built-in load balancing.

LiveKit provides SIP support for [telephony integration](https://docs.livekit.io/agents/start/telephony.md) and full-featured [frontend SDKs](https://docs.livekit.io/agents/start/frontend.md) in multiple languages. It uses [WebRTC](https://docs.livekit.io/intro.md#what-is-webrtc) transport for end-user devices, enabling high-quality, low-latency realtime experiences. To learn more, see [LiveKit Agents](https://docs.livekit.io/agents.md).

## SpaceXAI integration guides

The following links provide more information on each available SpaceXAI component in LiveKit Agents.

- **[Grok LLM](https://docs.livekit.io/agents/models/llm/spacexai.md)**: Grok models, through LiveKit Inference or the SpaceXAI plugin.

- **[Grok TTS](https://docs.livekit.io/agents/models/tts/spacexai.md)**: Grok Text to Speech API, through LiveKit Inference or the SpaceXAI plugin.

- **[Grok STT](https://docs.livekit.io/agents/models/stt/spacexai.md)**: Grok Speech to Text API, through LiveKit Inference or the SpaceXAI plugin.

- **[Grok Voice Agent API](https://docs.livekit.io/agents/models/realtime/spacexai.md)**: Grok Voice Agent API, through LiveKit Inference or the SpaceXAI plugin.

- **[Expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md)**: Let the LLM shape SpaceXAI delivery with prosody, sounds, and pauses automatically.

---

This document was rendered at 2026-12-24T14:31:35.175Z.
For the latest version of this document, see [https://docs.livekit.io/agents/integrations/spacexai.md](https://docs.livekit.io/agents/integrations/spacexai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).