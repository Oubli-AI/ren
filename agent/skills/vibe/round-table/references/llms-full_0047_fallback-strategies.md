
## Fallback strategies

## Overview

In realtime voice conversations, a model API failure can leave the agent unable to continue. Fallback strategies let you define backup providers that automatically take over when the primary provider fails.

Choose a fallback mechanism based on where your models come from:

| Mechanism | Use it when | Model types | Where fallback runs | SDKs |
| --- | --- | --- | --- | --- |
| [LiveKit Inference fallback](#inference) | Your models come from LiveKit Inference. | STT, TTS | LiveKit Inference | Python, Node.js |
| [Fallback adapter](#fallback-adapter) | You use plugins, or you need LLM fallback. | STT, TTS, LLM | Your agent process | Python, Node.js |
| [Realtime model fallback adapter](#realtime) | You use a realtime model. | Realtime | Your agent process | Python |

You can combine mechanisms in one session. For example, use LiveKit Inference fallback for STT and TTS, and a fallback adapter for a plugin LLM.

A successful fallback doesn't raise an `AgentSession` [error event](https://docs.livekit.io/reference/agents/events.md#error-event). The session emits an error event only when no provider can serve the request. In Node.js, a TTS instance that fails after it starts sending audio also causes an error event. To learn more, see [TTS behavior](#fallback-adapter-tts).

## LiveKit Inference fallback

If you use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), you can configure fallback models directly with the `fallback` parameter on `inference.STT` and `inference.TTS`. Fallback logic runs server-side in the LiveKit Inference service, so your agent code doesn't need to manage retries or health checks.

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/nova-3",
        language="en",
        fallback=[
            {"model": "assemblyai/universal-streaming"},
        ],
    ),
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="fa4c9eb3dccc4806b382b40d61c6b10a",
        language="en",
        fallback=[
            {
                "model": "cartesia/sonic-3",
                "voice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
            },
        ],
    ),
    # ... llm, etc.
)

```

---

**Node.js**:

```typescript
import { inference, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  stt: new inference.STT({
    model: 'deepgram/nova-3',
    language: 'en',
    fallback: [{ model: 'assemblyai/universal-streaming' }],
  }),
  tts: new inference.TTS({
    model: 'fishaudio/s3-pro',
    voice: 'fa4c9eb3dccc4806b382b40d61c6b10a',
    language: 'en',
    fallback: [
      {
        model: 'cartesia/sonic-3',
        voice: '9626c31c-bec5-4cca-baa8-f8ba9e84c8bc',
      },
    ],
  }),
  // ... llm, etc.
});

```

The model in the top-level parameter is the primary. LiveKit Inference tries models in the following order:

1. The primary model.
2. For a [custom voice](https://docs.livekit.io/agents/models/tts/custom-voices.md#fallback), the same voice on the other providers where the clone is ready.
3. The models in `fallback`, in the order you list them.
4. For TTS, the [default fallback models](#inference-default-models), unless you opt out.

### Fallback entries

The `fallback` parameter accepts a single entry or a list. Each entry takes one of the following forms:

- **String:** a model ID, such as `"deepgram/nova-3"`. For TTS, add a voice after a colon: `"provider/model:voice"`. A TTS string without a voice uses the model's default voice.
- **Object:** a `model` field, plus `voice` for TTS. To pass provider-specific options to a fallback model, add `extra_kwargs` (Python) or `extraKwargs` (Node.js).

**Python**:

```python
tts = inference.TTS(
    model="fishaudio/s3-pro",
    voice="fa4c9eb3dccc4806b382b40d61c6b10a",
    fallback=[
        # String form
        "rime/coda:celeste",
        # Object form with provider-specific options
        {
            "model": "cartesia/sonic-3",
            "voice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
            "extra_kwargs": {"speed": "fast"},
        },
    ],
)

```

---

**Node.js**:

```typescript
const tts = new inference.TTS({
  model: 'fishaudio/s3-pro',
  voice: 'fa4c9eb3dccc4806b382b40d61c6b10a',
  fallback: [
    // String form
    'rime/coda:celeste',
    // Object form with provider-specific options
    {
      model: 'cartesia/sonic-3',
      voice: '9626c31c-bec5-4cca-baa8-f8ba9e84c8bc',
      extraKwargs: { speed: 'fast' },
    },
  ],
});

```

### Default fallback models

For TTS, LiveKit Inference tries these models last, in order:

1. `inworld/inworld-tts-2`
2. `cartesia/sonic-3.5`
3. `deepgram/aura-2`

Each model uses its own default voice and ignores your model options.

LiveKit Inference skips models that don't support the session language. `deepgram/aura-2` also needs a language. The Node.js SDK sends English (`en`) by default. The Python SDK sends no language unless you set `language`.

LiveKit Inference doesn't use the default fallback models if your project can't use the primary model, or if the primary model rejects your model options or language. If no provider can resolve your [custom voice](https://docs.livekit.io/agents/models/tts/custom-voices.md#fallback) ID, the session fails to start.

#### Opt out

On `inference.TTS`, set `disable_system_default_fallback=True` in Python (livekit-agents 1.8.13 or later) or `disableSystemDefaultFallback: true` in Node.js (@livekit/agents 1.10.1 or later). Your `fallback` list and automatic custom voice fallback still work.

### Behavior

LiveKit Inference tries the next model in the chain when the current model fails. It stops when a model serves the request, every model has failed, or the client disconnects.

#### TTS

LiveKit Inference moves to the next TTS model when the current model fails, returns an error, or stops producing audio. It doesn't fall back when your agent cancels the request or the call ends. LiveKit Inference skips a fallback model that doesn't support your model options or the session language.

If a model fails after it starts sending audio, LiveKit Inference replays the whole turn from the start on the next model. Audio that already reached the listener can't be recalled, so the listener might hear the start of the utterance twice, the second time in the fallback model's voice. Very long turns can't be replayed. If the model fails during one, the turn ends with an error.

LiveKit Inference doesn't probe failed models in the background. After a model fails, it stays out of the chain until the chain starts again from the primary model. The chain starts again in the following cases:

- A turn ends with an error, for example after every model fails.
- The voice, model, language, or model options change.
- The agent reconnects.

LiveKit Inference also skips a model that stalls for a short time, unless no other model is available.

Every model in the chain uses the sample rate and encoding of the session. A model in `fallback` never inherits the primary model's voice. If a fallback entry has no voice, LiveKit Inference uses that model's default voice.

LiveKit Inference bills each turn once, to the model that serves it, even when the turn is replayed on a fallback model. A fallback model can have a different [rate](https://livekit.com/pricing/inference#tts) than your primary model.

Listen for [`fallback_activated`](https://docs.livekit.io/reference/agents/events.md#fallback_activated) on `inference.TTS` to see which model took over and why, when known. For [default fallback models](#inference-default-models), `fallback_type` (`fallbackType` in Node.js) is `system_default`.

#### Expressive mode

Fallback models that use a different format may lose [expressive](https://docs.livekit.io/agents/models/tts/expressive.md) instructions. `deepgram/aura-2` doesn't support expressive mode and may read tags aloud. To avoid it, [opt out](#inference-default-models-opt-out) of default fallback models and leave it out of `fallback`.

## Fallback adapter

The fallback adapter runs fallback logic directly in your agent process using plugins. Use it when you need LLM fallback support, or when you're connecting to providers that aren't available through LiveKit Inference.

**Python**:

```python
from livekit.agents import AgentSession, llm, stt, tts
from livekit.plugins import assemblyai, cartesia, deepgram, inworld, openai

session = AgentSession(
    stt=stt.FallbackAdapter(
        [
            deepgram.STT(),
            assemblyai.STT(),
        ]
    ),
    llm=llm.FallbackAdapter(
        [
            openai.responses.LLM(model="gpt-4o"),
            openai.LLM.with_azure(model="gpt-4o", ...),
        ]
    ),
    tts=tts.FallbackAdapter(
        [
            cartesia.TTS(...),
            inworld.TTS(...),
        ]
    ),
)

```

---

**Node.js**:

```typescript
import { llm, stt, tts, voice } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as deepgram from '@livekit/agents-plugin-deepgram';
import * as inworld from '@livekit/agents-plugin-inworld';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
  stt: new stt.FallbackAdapter({
    sttInstances: [new deepgram.STT(), new assemblyai.STT()],
  }),
  llm: new llm.FallbackAdapter({
    llms: [
      new openai.LLM({ model: 'gpt-4o' }),
      openai.LLM.withAzure({ model: 'gpt-4o' }),
    ],
  }),
  tts: new tts.FallbackAdapter({
    ttsInstances: [new cartesia.TTS(), new inworld.TTS()],
  }),
});

```

The first instance in each list is the primary. Subsequent instances are tried in order if it fails.

### Behavior

The fallback adapter switches providers when a request to a provider fails after its retries. This includes connection failures, timeouts, and HTTP errors. The adapter applies partial output guards to avoid disrupting output that the user has already started receiving:

- **STT**: no partial output guard. The adapter switches to the next provider on any error.
- **TTS**: if audio has already been pushed to the speaker, the adapter doesn't switch to a backup provider mid-utterance, because the backup would repeat speech the user already heard. The utterance ends early. What happens next depends on the SDK, as described in [TTS behavior](#fallback-adapter-tts).
- **LLM**: if text or tool calls have already been streamed to the user, the adapter raises the error rather than restarting the response with a different model. Set `retry_on_chunk_sent=True` on `llm.FallbackAdapter` to override this and allow mid-stream fallback.

By default, the adapter uses the first available LLM in the list. If that LLM fails, the adapter switches to the next LLM and probes the failed LLM in the background. When the failed LLM recovers, it becomes the primary LLM again.

Use sticky mode to stay on the current LLM until it fails, even after a higher-priority LLM recovers. This prevents repeated switches when a provider is intermittently available. Set `sticky=True` (Python only):

```python
llm.FallbackAdapter(
    [
        openai.responses.LLM(model="gpt-4o"),
        openai.LLM.with_azure(model="gpt-4o", ...),
    ],
    sticky=True,
)

```

#### TTS behavior

The TTS adapter retries each instance before it moves to the next one. To change the number of retries, set `max_retry_per_tts` (Python) or `maxRetryPerTTS` (Node.js). The default is `2`.

In both SDKs, any error from an instance before it sends audio makes the adapter move to the next instance. The Python and Node.js adapters differ in the following ways:

| Behavior | Python | Node.js |
| --- | --- | --- |
| Failure after audio starts | Marks the instance as unavailable, logs a warning, and ends the utterance early without raising an error. | Raises a non-retryable `APIConnectionError`, which `AgentSession` reports as an error event. The instance stays available. |
| Recovery probes | When a request skips an unavailable instance or fails on it before audio starts, the adapter synthesizes that request's text on the instance in the background. It probes once per request. | The adapter synthesizes a short fixed phrase on the failed instance every `recoveryDelayMs` milliseconds until it succeeds. The default is `1000`. |
| Output sample rate | The value of `sample_rate`, if you set it. Otherwise, the highest sample rate among the instances. | The highest sample rate among the instances. |

If an instance uses a different sample rate, the adapter converts its audio to the output sample rate. All instances must have the same number of channels. Recovery probes are real synthesis requests, so your TTS provider bills for them.

When every instance is unavailable, the adapter tries all of them again, starting with the primary. If they all fail, `AgentSession` emits an [error event](https://docs.livekit.io/reference/agents/events.md#error-event).

### Availability events

The fallback adapter emits an availability event when it marks a provider as unavailable and again when the provider recovers. The event name depends on the adapter: `stt_availability_changed`, `llm_availability_changed`, or `tts_availability_changed`. The adapter emits these events on itself, not on `AgentSession`. Register the listener on the adapter instance.

The event has two fields: the affected instance (`stt`, `llm`, or `tts`) and `available`, which is `false` after a failure and `true` after recovery.

**Python**:

```python
import logging

from livekit.agents import AgentSession, tts
from livekit.plugins import cartesia, inworld

logger = logging.getLogger("agent")

fallback_tts = tts.FallbackAdapter([cartesia.TTS(...), inworld.TTS(...)])

@fallback_tts.on("tts_availability_changed")
def on_tts_availability_changed(ev: tts.AvailabilityChangedEvent):
    state = "available" if ev.available else "unavailable"
    logger.warning(f"{ev.tts.label} is {state}")

session = AgentSession(
    tts=fallback_tts,
    # ... stt, llm, etc.
)

```

---

**Node.js**:

```typescript
import { log, tts, voice } from '@livekit/agents';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as inworld from '@livekit/agents-plugin-inworld';
import type { EventEmitter } from 'node:events';

// Inside your entry function
const fallbackTts = new tts.FallbackAdapter({
  ttsInstances: [new cartesia.TTS(), new inworld.TTS()],
});

// The TTS event types don't include availability events, so listen through EventEmitter
const emitter: EventEmitter = fallbackTts;
emitter.on('tts_availability_changed', (ev: tts.AvailabilityChangedEvent) => {
  const state = ev.available ? 'available' : 'unavailable';
  log().warn(`${ev.tts.label} is ${state}`);
});

const session = new voice.AgentSession({
  tts: fallbackTts,
  // ... stt, llm, etc.
});

```

## Realtime model fallback adapter

Available in:
- [ ] Node.js
- [x] Python

The realtime model fallback adapter switches between [realtime models](https://docs.livekit.io/agents/models/realtime.md) when the active model fails. The chat context carries over to the new model, so the agent picks up the conversation where it left off.

```python
from livekit.agents import AgentSession, llm
from livekit.plugins import google, openai

realtime_llm = llm.RealtimeModelFallbackAdapter(
    [
        openai.realtime.RealtimeModel(),
        openai.realtime.RealtimeModel.with_azure(azure_deployment="gpt-realtime"),
        google.realtime.RealtimeModel(),
    ]
)

session = AgentSession(llm=realtime_llm)

```

The first model in the list is the primary. Subsequent models are tried in order if it fails.

### Behavior

The realtime model fallback adapter switches models only on errors that the model can't recover from. For recoverable errors, the model's plugin reconnects on its own.

When the adapter switches models, it does the following:

- Interrupts the agent and saves what the user already heard to the chat context.
- Starts the next available model and loads the chat context onto it.
- Regenerates the interrupted reply on the new model. Set `regenerate_on_swap=False` to skip this step.
- Drops any user audio that arrives during the switch.

A failed model is unavailable for 10 seconds, after which the adapter can choose it again. Set `cooldown` to change this duration in seconds. `AgentSession` receives an unrecoverable error only when no model is left to try.

All models in the list must use the same settings for audio output and server-side turn detection. If they don't match, the adapter raises a `ValueError` when you create it. [Full-duplex](https://docs.livekit.io/agents/models/realtime.md#realtime-model-types) models aren't supported.

When a model fails or becomes available again, the adapter emits a `realtime_availability_changed` event so you can observe the change from your agent code.

### Restart the session

You can restart the realtime model session without waiting for an error. The chat context carries over to the new session.

```python
# Restart the current model with a fresh session
await realtime_llm.restart_session()

# Or switch to the next available model
await realtime_llm.restart_session(switch_model=True)

```

---

### Prebuilt components

#### Prebuilt tasks

---

## Prebuilt tasks

Available in:
- [x] Node.js
- [x] Python

## Overview

LiveKit Agents includes a number of ready-made task components that you can use to reliably solve recurring problems in voice AI. These tasks have been tested and tuned based on real-world scenarios and can help you rapidly build your own voice AI applications.

> ℹ️ **Tasks overview**
> 
> Tasks are a way to break your agent's logic into well-scoped, reliable chunks. In addition to the prebuilt tasks, you can also easily build your own custom tasks to perform any job you need. For more information, see [Tasks and task groups](https://docs.livekit.io/agents/logic/tasks.md).

In Python, import these tasks from the [livekit.agents.beta.workflows](https://docs.livekit.io/reference/python/livekit/agents/beta/workflows/index.html) module. In Node.js, `WarmTransferTask` is in the `workflows` namespace.

LiveKit Agents includes the following prebuilt tasks. All of them are available in Python, and `WarmTransferTask` is also available in Node.js:

| Task | Description |
| --- | --- |
| [GetNameTask](https://docs.livekit.io/agents/prebuilt/tasks/get-name.md) | Collect and validate a user's name. Configurable first, middle, and last name parts with optional spelling verification. |
| [GetEmailTask](https://docs.livekit.io/agents/prebuilt/tasks/get-email.md) | Collect and validate an email address from the user. Handles noisy voice transcription and spoken patterns. |
| [GetAddressTask](https://docs.livekit.io/agents/prebuilt/tasks/get-address.md) | Collect and validate a complete mailing address. Supports international formats and spoken input. |
| [GetDOBTask](https://docs.livekit.io/agents/prebuilt/tasks/get-dob.md) | Collect and validate a date of birth. Handles spoken dates and optional time of birth. |
| [GetPhoneNumberTask](https://docs.livekit.io/agents/prebuilt/tasks/get-phone-number.md) | Collect and validate a phone number. Normalizes spoken digits and supports international formats. |
| [GetDtmfTask](https://docs.livekit.io/agents/prebuilt/tasks/get-dtmf.md) | Collect keypad (DTMF) or spoken digits from callers. For IVR menus, PIN entry, and digit capture. |
| [WarmTransferTask](https://docs.livekit.io/agents/prebuilt/tasks/warm-transfer.md) | Execute an agent-assisted warm transfer. Dials the human agent via SIP, plays hold music, and hands off context. |

## Usage

Await a prebuilt task from within your agent, typically from a [function tool](https://docs.livekit.io/agents/logic/tools.md). The task runs until it completes and returns a result. You can run tasks inside a [task group](https://docs.livekit.io/agents/logic/tasks.md) to chain or sequence them.

## Customization

Prebuilt tasks support customization so you can adapt them to your use case. Use the `extra_instructions` parameter to append instructions to a task's default behavior. The task's LLM receives both the built-in instructions and your extra text, so you can steer prompts, add context, or change when to use optional tools. Some tasks also accept a `tools` parameter so you can add or substitute function tools. See each task's parameters section for details.
