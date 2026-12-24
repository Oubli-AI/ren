
## Answering machine detection

## Overview

An outbound call often reaches a machine before it reaches a person, such as an IVR menu, call screening, or a voicemail greeting. Answering machine detection (AMD) identifies each machine, and your agent handles it: the agent picks a menu option, answers the screening questions, or leaves a voicemail message. When a person answers, AMD completes and your agent continues the call.

## How AMD works

AMD repeats these steps for each turn of the call:

1. The participant speaks.
2. AMD gives the turn a category, such as `machine-ivr`.
3. Most categories also set the stage. The stage persists until a later turn changes it, and it determines how the agent replies. For example, in the `machine-ivr` stage, the agent picks a menu option.
4. When a person answers or the call can't continue, AMD completes.

AMD works on transcripts only. It doesn't detect beeps, tones, or hold music from audio.

### Categories

Each classified turn gets one of these categories:

| Category | Effect | Description |
| --- | --- | --- |
| `machine-screening` | Sets the stage | Call screening asks who is calling or why, for example on iOS or Android. The agent answers the screening questions and waits for the next prompt. |
| `machine-ivr` | Sets the stage | An IVR menu asks for a spoken choice or a DTMF key. The agent picks an option with the built-in DTMF tool or a short spoken answer, then waits for the next prompt. |
| `machine-vm` | Sets the stage | A voicemail greeting asks for a message. The agent leaves a message. |
| `wait` | This turn only | Speech that asks nothing, such as a hold or transfer announcement, an ad, or a notice. The agent stays silent. The stage doesn't change. |
| `uncertain` | This turn only | Not enough evidence. The agent replies by the rules of the current stage. The stage doesn't change. |
| `human` | Completes AMD | A person is ready to talk. AMD completes and your agent continues the call. |
| `machine-unavailable` | Completes AMD | The call can't complete, for example the mailbox is full or the number is out of service. AMD completes and cancels pending speech. |

A call can move between stages in any order, for example from `machine-ivr` to `machine-screening` to `human`. When a prediction doesn't fit the current stage, AMD changes the stage to match the prediction.

### Replies during AMD

While the call is in a machine stage (`machine-screening`, `machine-ivr`, or `machine-vm`), AMD controls how your agent replies:

- **Stage instructions**: AMD adds short instructions for that stage to the reply. These instructions don't enter the chat history of your agent. To replace or turn off the instructions for a stage, see [Handle a stage yourself](#customer-handled-stages).
- **Wait for silence**: A reply plays only after the participant is silent for 1.5 seconds by default. The agent doesn't talk over a menu or a greeting.
- **One voicemail message**: The agent leaves one voicemail message at most. After the message, AMD keeps listening for a short time, so the agent can answer a menu that follows, such as "press 1 to send."
- **DTMF in menus only**: The built-in DTMF tool `send_dtmf_events` is available only in the `machine-ivr` stage.
- **Confirm a person after a machine**: A short greeting such as "Hi, you've reached Sam" can be a person or a voicemail greeting. After a menu or call screening, AMD waits for one more turn before it completes as `human`. The agent replies to the first turn as usual.

To have AMD only classify, without this control, see [Classify only](#classify-only).

### Call screening

Many iOS and Android phones can screen calls: the phone answers and asks who is calling and why. In the `machine-screening` stage, the agent answers these questions. To help the agent answer well, include the caller name, the business, and the reason for the call in the agent's instructions.

To hang up at call screening instead, set the screening instructions to `None` in Python or `null` in Node.js. To learn more, see [Handle a stage yourself](#customer-handled-stages).

## Usage

AMD listens to the audio of one participant, the callee. When you start AMD depends on how the call reaches the room:

- [SIP call](#sip-call): Start AMD before you create the SIP participant.
- [Twilio Connector](#twilio-connector): Start AMD after the callee answers.
- [Other participants](#other-participants): Start AMD after the audio track of the participant arrives.

### SIP call

Start AMD before you create the SIP participant, so detection is ready before audio starts to arrive. By default, AMD starts listening when the call is answered and ignores audio before the answer. To change this, set the AMD option `wait_until_answered` to `False` (`waitUntilAnswered: false` in Node.js).

**Python**:

Open the async context manager, then create the SIP participant inside it. Pass `participant_identity` so AMD listens to that participant. The `execute()` method returns an `AMDCompletedEvent` when AMD completes.

```python
import asyncio

from livekit import api
from livekit.agents import AMD, AMDCategory, AMDReason

await session.start(agent=MyAgent(), room=ctx.room)

async with AMD(session, participant_identity=participant_identity) as detector:
    try:
        await ctx.api.sip.create_sip_participant(
            api.CreateSIPParticipantRequest(
                room_name=ctx.room.name,
                sip_trunk_id=outbound_trunk_id,
                sip_call_to=phone_number,
                participant_identity=participant_identity,
                wait_until_answered=True,
            ),
            timeout=45,
        )
    except (api.SipCallError, asyncio.TimeoutError):
        ctx.shutdown("call not answered")
        return
    # The call may end just before wait_until_answered returns.
    if participant_identity not in ctx.room.remote_participants:
        ctx.shutdown("participant missing")
        return

    result = await detector.execute()

logger.info("amd completed", extra={"category": result.category, "reason": result.reason})

if result.is_error or result.reason == AMDReason.PARTICIPANT_DISCONNECTED:
    ctx.shutdown(result.reason.value)
elif result.voicemail_message_played and result.category != AMDCategory.HUMAN:
    ctx.shutdown("voicemail completed")
elif result.category == AMDCategory.MACHINE_UNAVAILABLE:
    ctx.shutdown("machine unavailable")

```

---

**Node.js**:

Create the detector, call `start()`, then create the SIP participant. Pass `participantIdentity` so AMD listens to that participant. The `execute()` method returns an `AMDCompletedEvent` when AMD completes. Call `aclose()` in a `finally` block so AMD cleans up on every path.

```typescript
import { voice } from '@livekit/agents';
import { SipClient, TwirpError } from 'livekit-server-sdk';

await session.start({ agent: new MyAgent(), room: ctx.room });

const sip = new SipClient(
  process.env.LIVEKIT_URL!,
  process.env.LIVEKIT_API_KEY,
  process.env.LIVEKIT_API_SECRET,
);
const detector = new voice.AMD(session, { participantIdentity });

let result: voice.AMDCompletedEvent;
await detector.start();
try {
  try {
    await sip.createSipParticipant(outboundTrunkId, phoneNumber, ctx.room.name!, {
      participantIdentity,
      waitUntilAnswered: true,
      timeout: 45,
    });
  } catch (error) {
    // Only a call that failed with a SIP status, such as busy, or timed out ends here.
    // Other errors, such as a wrong trunk ID, propagate.
    const callFailed =
      error instanceof TwirpError && error.metadata?.sip_status_code !== undefined;
    const timedOut = error instanceof Error && error.name === 'TimeoutError';
    if (!callFailed && !timedOut) {
      throw error;
    }
    ctx.shutdown('call not answered');
    return;
  }
  // The call may end just before waitUntilAnswered returns.
  if (!ctx.room.remoteParticipants.has(participantIdentity)) {
    ctx.shutdown('participant missing');
    return;
  }
  result = await detector.execute();
} finally {
  await detector.aclose();
}

logger.info({ category: result.category, reason: result.reason }, 'amd completed');

if (result.isError || result.reason === voice.AMDReason.PARTICIPANT_DISCONNECTED) {
  ctx.shutdown(result.reason);
} else if (result.voicemailMessagePlayed && result.category !== voice.AMDCategory.HUMAN) {
  ctx.shutdown('voicemail completed');
} else if (result.category === voice.AMDCategory.MACHINE_UNAVAILABLE) {
  ctx.shutdown('machine unavailable');
}

```

> ℹ️ **Stored outbound trunk**
> 
> The examples use a stored outbound trunk (`sip_trunk_id` in Python, the first argument of `createSipParticipant` in Node.js). You can also use [inline trunk configuration](https://docs.livekit.io/telephony/making-calls/outbound-calls.md#inline-trunk). To learn more, see [Outbound trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md). The examples work with any SIP provider. To use Twilio, see [Create and configure a Twilio SIP trunk](https://docs.livekit.io/telephony/start/providers/twilio.md).

### Twilio Connector

The [Twilio Connector](https://docs.livekit.io/telephony/connectors/twilio.md) bridges a Twilio call into the room over a media stream instead of SIP. The connector participant publishes audio only after the callee answers. Place the call first, wait for the audio track of the participant, and then start AMD.

Also turn off the acoustic echo cancellation (AEC) warmup. During the warmup, the callee can't interrupt the agent. The session skips the warmup for outbound SIP calls, but it can't tell that a connector call is outbound.

**Python**:

```python
import asyncio
from xml.sax.saxutils import quoteattr

from livekit import api, rtc
from livekit.agents import AMD, AgentSession, utils

session = AgentSession(
    # ... your STT, LLM, and TTS
    aec_warmup_duration=None,
)
await session.start(agent=MyAgent(), room=ctx.room)

connect = await ctx.api.connector.connect_twilio_call(
    api.ConnectTwilioCallRequest(
        twilio_call_direction=api.ConnectTwilioCallRequest.TwilioCallDirection.TWILIO_CALL_DIRECTION_OUTBOUND,
        room_name=ctx.room.name,
        participant_identity=participant_identity,
    )
)
twiml = f"<Response><Connect><Stream url={quoteattr(connect.connect_url)}/></Connect></Response>"
# Place the call through the Twilio Calls API with this TwiML.
await place_twilio_call(to=phone_number, from_=twilio_number, twiml=twiml)

try:
    await asyncio.wait_for(
        utils.wait_for_track_publication(
            ctx.room, identity=participant_identity, kind=rtc.TrackKind.KIND_AUDIO
        ),
        timeout=45,
    )
except asyncio.TimeoutError:
    ctx.shutdown("call not answered")
    return

async with AMD(session, participant_identity=participant_identity) as detector:
    result = await detector.execute()

```

---

**Node.js**:

```typescript
import { voice, waitForTrackPublication } from '@livekit/agents';
import { TrackKind } from '@livekit/rtc-node';
import { ConnectTwilioCallRequest_TwilioCallDirection, ConnectorClient } from 'livekit-server-sdk';

const session = new voice.AgentSession({
  // ... your STT, LLM, and TTS
  aecWarmupDuration: null,
});
await session.start({ agent: new MyAgent(), room: ctx.room });

const connector = new ConnectorClient(
  process.env.LIVEKIT_URL!,
  process.env.LIVEKIT_API_KEY,
  process.env.LIVEKIT_API_SECRET,
);
const { connectUrl } = await connector.connectTwilioCall({
  twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.OUTBOUND,
  roomName: ctx.room.name!,
  participantIdentity,
});
const streamUrl = connectUrl
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');
const twiml = `<Response><Connect><Stream url="${streamUrl}"/></Connect></Response>`;
// Place the call through the Twilio Calls API with this TwiML.
await placeTwilioCall({ to: phoneNumber, from: twilioNumber, twiml });

try {
  await waitForTrackPublication({
    room: ctx.room,
    identity: participantIdentity,
    kind: TrackKind.KIND_AUDIO,
    signal: AbortSignal.timeout(45_000),
  });
} catch {
  ctx.shutdown('call not answered');
  return;
}

const detector = new voice.AMD(session, { participantIdentity });
let result: voice.AMDCompletedEvent;
await detector.start();
try {
  result = await detector.execute();
} finally {
  await detector.aclose();
}

```

Twilio reports an unanswered call only through status webhooks, so the examples cap the wait for the answer. Handle the result as you would for a SIP call. For the Twilio Calls API request and for ending the Twilio call on shutdown, see the full examples in [Additional resources](#additional-resources).

### Other participants

AMD works with any participant that publishes audio. After AMD starts, it waits 5 seconds for the audio track of the participant. If the track doesn't arrive in that time, AMD completes with `participant_missing`. If the participant publishes audio only after the call is answered, start AMD after its audio track arrives, as in the [Twilio Connector](#twilio-connector) example.

## Completion

AMD completes when one of these happens. The `reason` field of the result tells you which one:

| Reason | Trigger |
| --- | --- |
| `finished` | A `human` or `machine-unavailable` prediction, or a prediction that enters a stage you handle yourself. |
| `max_uncertain_turns` | Too many consecutive `uncertain` predictions (3 by default). |
| `inference_timeout` | Too many classifications in a row passed their deadline (3 by default). |
| `idle_timeout` | No speech or agent activity for the idle timeout (10 seconds by default), or for the voicemail idle timeout in the `machine-vm` stage. After a `wait` prediction, such as hold music, the idle timer pauses until the next prediction. |
| `timeout` | The overall timeout (60 seconds by default) passed since AMD started listening. |
| `participant_missing` | No participant or audio track arrived within 5 seconds. |
| `participant_disconnected` | The participant disconnected, or the room disconnected before the participant joined. |
| `agent_changed` | An agent handoff happened while AMD was active. When AMD [only classifies](#classify-only), a handoff doesn't complete AMD. |
| `internal_error` | A background task or a prediction listener raised an error. |
| `cancelled` | AMD was closed, or the session closed, before AMD completed. |

The `category` field of the result is the stage when AMD completed. If the voicemail message played and the mailbox then said goodbye, the category is the stage before it, such as `machine-vm`, not `machine-unavailable`.

The `is_error` field of the result (`isError` in Node.js) is true when AMD stopped without detecting the call. The reasons are `internal_error`, `participant_missing`, `agent_changed`, and `cancelled`.

After AMD completes, the session replies to later turns as usual. AMD doesn't end the call. If the category is `machine-unavailable`, or if `is_error` is true, end the call in your own code, as the [SIP call](#sip-call) example shows.

## Handle a stage yourself

Set the screening, voicemail, or IVR instructions to `None` in Python or `null` in Node.js to handle that stage in your own code. When the call enters that stage, AMD completes with reason `finished` and the stage as the category. The agent doesn't reply to that turn, and AMD cancels pending speech. Before the next participant turn, hang up or continue the call in your own code, for example with a handoff to another agent.

For example, to hang up at the first voicemail prediction instead of leaving a message:

**Python**:

```python
async with AMD(session, voicemail_instructions=None) as detector:
    # Create the SIP participant here.
    result = await detector.execute()

if result.category is AMDCategory.MACHINE_VM:
    ctx.shutdown("voicemail")

```

---

**Node.js**:

```typescript
const detector = new voice.AMD(session, { voicemailInstructions: null });
await detector.start();
try {
  // Create the SIP participant here.
  const result = await detector.execute();
  if (result.category === voice.AMDCategory.MACHINE_VM) {
    ctx.shutdown('voicemail');
  }
} finally {
  await detector.aclose();
}

```

To change what the agent says in a stage, pass your own instructions instead. For example, pass a voicemail script that your compliance team approved as the voicemail instructions.

## Classify only

By default, AMD holds each reply until it classifies the turn, and the agent handles each machine. To have AMD only classify, set `gate_replies` to `False` in Python or `gateReplies` to `false` in Node.js. AMD reports the category, and your code decides what to do. Use this when the agent must not interact with machines.

**Python**:

```python
async with AMD(session, gate_replies=False) as detector:
    # Create the SIP participant here.
    result = await detector.execute()

if result.category not in (AMDCategory.HUMAN, AMDCategory.UNCERTAIN):
    await session.interrupt(force=True)
    ctx.shutdown(result.category.value)

```

---

**Node.js**:

```typescript
const detector = new voice.AMD(session, { gateReplies: false });
await detector.start();
let result: voice.AMDCompletedEvent;
try {
  // Create the SIP participant here.
  result = await detector.execute();
} finally {
  await detector.aclose();
}

if (
  result.category !== voice.AMDCategory.HUMAN &&
  result.category !== voice.AMDCategory.UNCERTAIN
) {
  await session.interrupt({ force: true }).await;
  ctx.shutdown(result.category);
}

```

When AMD only classifies, it works as follows:

- **Replies**: The agent replies as it does without AMD. A reply doesn't wait for the prediction, so a person hears little, if any, added delay. A reply can play before AMD detects a machine, and AMD doesn't stop it. Interrupt the agent in your own code, as the example shows.
- **Completion**: AMD completes with reason `finished` at the first `human` or machine prediction. A `wait` or `uncertain` prediction doesn't complete AMD. The other [completion](#completion) reasons still apply, except `agent_changed`. If AMD completes for another reason, the result category is `uncertain`, and the example keeps the call.
- **Stage options**: AMD ignores the stage instructions, the human instructions, and the machine silence threshold. It adds no instructions and no DTMF tool.
- **Session**: AMD keeps your interruption settings. The `say()`, `generate_reply()`, and `update_agent()` methods (`generateReply()` and `updateAgent()` in Node.js), agent handoffs, and tasks that use the `AgentTask` class work as they do without AMD.
- **Opening**: AMD doesn't cancel the [opening](#opening) when it completes.
- **Realtime models**: AMD accepts any realtime model, including one with server-side turn detection. To learn more, see [Realtime models](#realtime).

## Let the agent speak first

By default, the callee speaks first, and the agent replies after AMD classifies the callee's first turn. To have the agent speak first, set an opening. Use fixed text, which the agent says as written, or instructions for a reply that the agent generates. Set at most one of the two.

**Python**:

```python
async with AMD(session, opening_text="Hi, this is Alex from Acme Dental.") as detector:
    # Create the SIP participant here.
    result = await detector.execute()

```

---

**Node.js**:

```typescript
const detector = new voice.AMD(session, { openingText: 'Hi, this is Alex from Acme Dental.' });
await detector.start();
try {
  // Create the SIP participant here.
  const result = await detector.execute();
} finally {
  await detector.aclose();
}

```

The opening follows these rules:

- **Start**: The opening starts when AMD starts listening. For a SIP participant with the default answer wait, that is after the call is answered.
- **Callee first**: If the callee is already speaking, or starts to speak before the opening plays, AMD drops the opening and doesn't retry it. The callee's turn gets a normal reply.
- **Other replies**: The opening is the only speech that plays before AMD classifies a turn. After it plays, the session's normal interruption handling applies.
- **No other early speech**: Don't also start speech before AMD, such as a reply in `on_enter` (`onEnter` in Node.js). AMD holds that speech, and the opening waits behind it.
- **Models**: Fixed text needs a TTS model. In Python, a realtime model that supports `say()` also works. A generated opening needs an LLM or a realtime model, and it can't call tools. With a realtime model, a cancelled opening can stay in the model's server-side history.

## Events

AMD emits events while it runs. Use them for logging and analytics. Only the `execute()` method and the stage instructions control the call. The table uses Python field names, and durations are in seconds. In Node.js, the fields use camelCase, such as `turnId` and `voicemailMessagePlayed`, and durations such as `speechDuration`, `delay`, and `inferenceDuration` are in milliseconds.

| Event | Description |
| --- | --- |
| `amd_prediction` | An `AMDPredictionEvent` for each classified turn, with `turn_id`, `category`, `stage` (the stage after this prediction), `reason`, `transcript`, `speech_duration`, `delay` (time from the end of the turn to the prediction), and `inference_duration`. A turn that a newer turn replaces before its prediction arrives gets no event, so turn IDs can skip numbers. For the `reason` values, see the list after this table. |
| `amd_menu_observed` | An `AMDMenuObservedEvent` for each IVR menu that AMD extracts, with the menu text and its `options` (`label`, `dtmf`, `spoken_response`). This event is for observability. AMD doesn't act on it. |
| `amd_completed` | An `AMDCompletedEvent` with `category`, `reason`, `voicemail_message_played`, `last_prediction`, and `is_error`. The `execute()` method returns this event. |

The `reason` field of an `amd_prediction` event is one of these values:

- `prediction`: The classifier returned a result.
- `reused`: An empty turn reused the last prediction.
- `inference_timeout`: The classification passed its deadline.
- `inference_error`: The classification failed.

A timeout or an error gives an `uncertain` prediction. Only timeouts count toward the maximum number of inference timeouts.

**Python**:

```python
from livekit.agents import AMD, AMDPredictionEvent

detector = AMD(session, participant_identity=participant_identity)

@detector.on("amd_prediction")
def on_prediction(event: AMDPredictionEvent) -> None:
    logger.info("amd prediction", extra={"category": event.category, "stage": event.stage})

async with detector:
    ...

```

---

**Node.js**:

```typescript
const detector = new voice.AMD(session, { participantIdentity });

detector.on('amd_prediction', (event) => {
  logger.info({ category: event.category, stage: event.stage }, 'amd prediction');
});

await detector.start();
try {
  // ...
} finally {
  await detector.aclose();
}

```

Predictions also appear in [Agent Console](https://cloud.livekit.io/projects/p_/agents/console) as `ANSWERING MACHINE DETECTION` events.

## Models

AMD uses two models: a classifier for each turn (an LLM or a decision model), and its own streaming STT.

AMD runs its STT on the participant audio, in addition to the session STT. The classifier gets both transcripts of each turn. Two STT models make different errors on short, noisy phone audio, and either transcript can be empty or late. With both, the classifier has more to go on. If the AMD STT fails, AMD uses the session transcript alone.

On LiveKit Cloud, AMD uses these defaults through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md):

- LLM: `google/gemma-4-31b-it`
- STT: `cartesia/ink-whisper`

You can change either model:

- **`llm`**: A LiveKit Inference model ID string (see [LLM models](https://docs.livekit.io/agents/models/llm.md)), an `LLM` instance, or a decision model that supports choice decisions. With a decision model, AMD doesn't extract IVR menus. Pass `None` in Python or `null` in Node.js to use the agent's own LLM. The LLM must support required function calls.
- **`stt`**: A LiveKit Inference model ID string (see [STT models](https://docs.livekit.io/agents/models/stt.md)) or a streaming `STT` instance. Pass `None` in Python or `null` in Node.js to use only the session transcripts.

AMD doesn't close models that you pass in. It closes models that it creates from strings.

### Realtime models

Your agent can use a realtime model when server-side turn detection is off and the model supports per-response tool choice and client-controlled tool replies. The session must have an STT, or AMD must have its own STT. A realtime model can't be the AMD classifier. If you pass `None` or `null` as the AMD LLM, or if AMD can't use the LiveKit Inference defaults, the agent must use an LLM.

When AMD [only classifies](#classify-only), the agent can use any realtime model. With server-side turn detection off, the session or AMD still needs an STT. With it on, AMD needs a transcript from the session STT, the AMD STT, or the user transcription of the model. AMD then classifies each final transcript when it arrives, and a final transcript can hold only part of what the callee says. This has these effects:

- A final transcript that holds only the start of a greeting can complete AMD as `human`.
- Each `uncertain` final transcript counts toward the maximum number of uncertain turns. If your STT splits a greeting into several short final transcripts, raise `max_uncertain_turns` (`maxUncertainTurns` in Node.js).
- Each final transcript cancels a classifier request that has no result yet. If final transcripts arrive faster than the classifier answers, AMD completes with reason `timeout`.

## Parameters

**Python**:

- **`llm`** _(LLM | DecisionModel | str | None)_ (optional): Classifier model. If not set, AMD uses `google/gemma-4-31b-it` through LiveKit Inference when LiveKit Cloud credentials are available, and otherwise the agent's own LLM. Pass `None` to always use the agent's own LLM. To learn more, see [Models](#models).

- **`stt`** _(STT | str | None)_ (optional): Streaming STT for AMD. If not set, AMD uses `cartesia/ink-whisper` through LiveKit Inference when LiveKit Cloud credentials are available, and otherwise only the session transcripts. Pass `None` to always use only the session transcripts.

- **`participant_identity`** _(str)_ (optional): Identity of the callee participant. If not set, AMD listens to the participant that the room I/O of the session links. Set this in rooms with other participants. When set, AMD also links the room I/O of the session to this participant.

- **`wait_until_answered`** _(bool)_ (optional) - Default: `True`: For a SIP participant, wait until the call is answered before AMD starts listening, and discard audio before the answer. The overall timeout starts at the answer. When `False`, AMD and the agent hear early media that the SIP provider sends before the answer. This option is separate from the `wait_until_answered` field of `CreateSIPParticipantRequest`.

- **`gate_replies`** _(bool)_ (optional) - Default: `True`: Controls whether AMD holds each reply until it classifies the turn. When `True`, the agent also handles each machine stage. When `False`, AMD only classifies. The agent replies as it does without AMD, and AMD completes at the first `human` or machine prediction. AMD then ignores the stage instructions, `human_instructions`, and `machine_silence_threshold`. To learn more, see [Classify only](#classify-only).

- **`screening_instructions`** _(str | None)_ (optional): Reply instructions in the `machine-screening` stage. The default tells the agent to answer the screening questions briefly with who it is and why it's calling. Set to `None` to make AMD complete when the call enters screening. To learn more, see [Handle a stage yourself](#customer-handled-stages).

- **`voicemail_instructions`** _(str | None)_ (optional): Instructions for the voicemail message. The default tells the agent to leave one concise message with who it is, why it's calling, and the next step. Set to `None` to make AMD complete at the first voicemail prediction, without a message.

- **`ivr_instructions`** _(str | None)_ (optional): Reply instructions in the `machine-ivr` stage. The default tells the agent to choose an option with `send_dtmf_events` or a short spoken answer, based on the purpose of the call. Set to `None` to make AMD complete when the call enters an IVR, without a reply.

- **`human_instructions`** _(str | None)_ (optional): Instructions for the reply to the first `human` turn after a machine stage. The default tells the agent that a person answered and that earlier automated prompts no longer apply. Set to `None` to keep the agent's own instructions.

- **`opening_text`** _(str | None)_ (optional): Fixed text that the agent says first, when AMD starts listening. Requires a TTS model or a realtime model that supports `say()`. Set at most one of `opening_text` and `opening_instructions`. Not set (the default), the callee speaks first. See [Let the agent speak first](#opening).

- **`opening_instructions`** _(str | None)_ (optional): Instructions for a reply that the agent generates and says first, when AMD starts listening. The reply can't call tools. Set at most one of `opening_text` and `opening_instructions`. See [Let the agent speak first](#opening).

- **`idle_timeout`** _(float)_ (optional) - Default: `10.0`: Seconds without speech or agent activity before AMD completes, outside the `machine-vm` stage. After a `wait` prediction, such as hold music, the timer pauses until the next prediction.

- **`voicemail_idle_timeout`** _(float)_ (optional) - Default: `10.0`: Seconds without speech or agent activity before AMD completes in the `machine-vm` stage. The timer restarts after the voicemail message plays, so the agent can answer a menu that follows the message.

- **`timeout`** _(float)_ (optional) - Default: `60.0`: Maximum seconds from the start of listening until AMD completes. Raise it to get through long call screening, IVR menus, or hold queues.

- **`inference_timeout`** _(float)_ (optional) - Default: `2.0`: Deadline in seconds for each classification. A turn without a result by the deadline gets an `uncertain` prediction and counts toward `max_inference_timeouts`.

- **`machine_silence_threshold`** _(float)_ (optional) - Default: `1.5`: Seconds of participant silence before a reply plays in a machine stage. `0` turns off the wait. With an STT-LLM-TTS pipeline, reply generation starts during the wait, so the wait doesn't add model latency. A realtime model starts to generate only after the silence.

- **`max_uncertain_turns`** _(int)_ (optional) - Default: `3`: Consecutive `uncertain` predictions before AMD completes. After a menu or call screening, the first `human` prediction also counts as `uncertain`.

- **`max_inference_timeouts`** _(int)_ (optional) - Default: `3`: Consecutive classification timeouts before AMD completes. A classification that returns in time resets the count.

---

**Node.js**:

Times are in milliseconds.

- **`llm`** _(LLM | DecisionModel | string | null)_ (optional): Classifier model. If not set, AMD uses `google/gemma-4-31b-it` through LiveKit Inference when LiveKit Cloud credentials are available, and otherwise the agent's own LLM. Pass `null` to always use the agent's own LLM. To learn more, see [Models](#models).

- **`stt`** _(STT | string | null)_ (optional): Streaming STT for AMD. If not set, AMD uses `cartesia/ink-whisper` through LiveKit Inference when LiveKit Cloud credentials are available, and otherwise only the session transcripts. Pass `null` to always use only the session transcripts.

- **`participantIdentity`** _(string)_ (optional): Identity of the callee participant. If not set, AMD listens to the participant that the room I/O of the session links. Set this in rooms with other participants. When set, AMD also links the room I/O of the session to this participant.

- **`waitUntilAnswered`** _(boolean)_ (optional) - Default: `true`: For a SIP participant, wait until the call is answered before AMD starts listening, and discard audio before the answer. The overall timeout starts at the answer. When `false`, AMD and the agent hear early media that the SIP provider sends before the answer. This option is separate from the `waitUntilAnswered` option of `createSipParticipant`.

- **`gateReplies`** _(boolean)_ (optional) - Default: `true`: Controls whether AMD holds each reply until it classifies the turn. When `true`, the agent also handles each machine stage. When `false`, AMD only classifies. The agent replies as it does without AMD, and AMD completes at the first `human` or machine prediction. AMD then ignores the stage instructions, `humanInstructions`, and `machineSilenceThreshold`. To learn more, see [Classify only](#classify-only).

- **`screeningInstructions`** _(string | null)_ (optional): Reply instructions in the `machine-screening` stage. The default tells the agent to answer the screening questions briefly with who it is and why it's calling. Set to `null` to make AMD complete when the call enters screening. To learn more, see [Handle a stage yourself](#customer-handled-stages).

- **`voicemailInstructions`** _(string | null)_ (optional): Instructions for the voicemail message. The default tells the agent to leave one concise message with who it is, why it's calling, and the next step. Set to `null` to make AMD complete at the first voicemail prediction, without a message.

- **`ivrInstructions`** _(string | null)_ (optional): Reply instructions in the `machine-ivr` stage. The default tells the agent to choose an option with `send_dtmf_events` or a short spoken answer, based on the purpose of the call. Set to `null` to make AMD complete when the call enters an IVR, without a reply.

- **`humanInstructions`** _(string | null)_ (optional): Instructions for the reply to the first `human` turn after a machine stage. The default tells the agent that a person answered and that earlier automated prompts no longer apply. Set to `null` to keep the agent's own instructions.

- **`openingText`** _(string | null)_ (optional): Fixed text that the agent says first, when AMD starts listening. Requires a TTS model. Set at most one of `openingText` and `openingInstructions`. Not set (the default), the callee speaks first. See [Let the agent speak first](#opening).

- **`openingInstructions`** _(string | null)_ (optional): Instructions for a reply that the agent generates and says first, when AMD starts listening. The reply can't call tools. Set at most one of `openingText` and `openingInstructions`. See [Let the agent speak first](#opening).

- **`idleTimeout`** _(number)_ (optional) - Default: `10000`: Milliseconds without speech or agent activity before AMD completes, outside the `machine-vm` stage. After a `wait` prediction, such as hold music, the timer pauses until the next prediction.

- **`voicemailIdleTimeout`** _(number)_ (optional) - Default: `10000`: Milliseconds without speech or agent activity before AMD completes in the `machine-vm` stage. The timer restarts after the voicemail message plays, so the agent can answer a menu that follows the message.

- **`timeout`** _(number)_ (optional) - Default: `60000`: Maximum milliseconds from the start of listening until AMD completes. Raise it to get through long call screening, IVR menus, or hold queues.

- **`inferenceTimeout`** _(number)_ (optional) - Default: `2000`: Deadline in milliseconds for each classification. A turn without a result by the deadline gets an `uncertain` prediction and counts toward `maxInferenceTimeouts`.

- **`machineSilenceThreshold`** _(number)_ (optional) - Default: `1500`: Milliseconds of participant silence before a reply plays in a machine stage. `0` turns off the wait. With an STT-LLM-TTS pipeline, reply generation starts during the wait, so the wait doesn't add model latency. A realtime model starts to generate only after the silence.

- **`maxUncertainTurns`** _(number)_ (optional) - Default: `3`: Consecutive `uncertain` predictions before AMD completes. After a menu or call screening, the first `human` prediction also counts as `uncertain`.

- **`maxInferenceTimeouts`** _(number)_ (optional) - Default: `3`: Consecutive classification timeouts before AMD completes. A classification that returns in time resets the count.

## Limitations

AMD has these limitations:

- AMD runs at the start of the call. It doesn't detect a transfer to voicemail later in the call.
- While AMD is active, `say()`, `generate_reply()`, and `update_agent()` (`generateReply()` and `updateAgent()` in Node.js) raise an error, and AMD cancels handoffs that tools return. To have the agent speak first, set an [opening](#opening). Start handoffs after AMD completes.
- You can't start AMD while an `AgentTask` runs. Finish the task first.
- While AMD is active, it turns on interruptions for the session and the agent, even if you turned them off. AMD restores your settings when it completes.
- When AMD [only classifies](#classify-only), the limitations on replies, handoffs, the `AgentTask` class, and interruptions don't apply.
- A split greeting at the start of the call, such as "Hi!" and then a voicemail greeting, can still complete as `human` on the first turn.
- Console mode can't place a phone call, so the AMD examples don't run in console mode.

## Migrate from single-turn AMD

Multi-turn AMD replaces single-turn AMD in both SDKs. To migrate, make these changes:

- **Handle the result after AMD completes.** The `execute()` method returns when AMD completes, which can take several turns. To see each prediction, listen for `amd_prediction` events.
- **Remove your own voicemail and IVR handling.** The agent now handles these stages. To keep your own handling for a stage, set its instructions to `None` in Python or `null` in Node.js.
- **Update code that checks the category.** The result category can now be `machine-screening`. In `amd_prediction` events, a turn can also have the new `wait` category.
- **Check the classifier.** The default LLM is `google/gemma-4-31b-it`. To use another model, set `llm`.
- **Expect a result when AMD closes early.** If AMD closes before it completes, `execute()` returns a result with reason `cancelled`. It no longer raises `RuntimeError` in Python or rejects in Node.js.
- **Create a new `AMD` for each call.** An `AMD` instance runs once. A second run raises an error.
- **Only classify with a realtime model that uses server-side turn detection.** Single-turn AMD ran with such a model. AMD now needs `gate_replies` set to `False` (`gateReplies` set to `false` in Node.js) for it. AMD then doesn't hold a reply before the prediction, and it doesn't interrupt the agent at a machine prediction. To learn more, see [Classify only](#classify-only).

**Python**:

- **Read `category` instead of `is_machine`.** The `execute()` method returns an `AMDCompletedEvent`, not an `AMDPredictionEvent`.
- **Update `reason` checks.** The `reason` field is now an `AMDReason` value. The values `llm`, `short_greeting`, `detection_timeout`, and `no_speech_timeout` no longer exist.
- **Turn off session IVR detection.** AMD raises `ValueError` when the session has `ivr_detection=True`.
- **Remove the old parameters.** These parameters no longer exist: `detection_options`, `ivr_detection`, `interrupt_on_machine`, `wait_until_finished`, and `suppress_compatibility_warning`. Use the [timeouts](#parameters) and the stage instructions.

---

**Node.js**:

- **Call `start()` and `aclose()`.** Call `await detector.start()` before you create the SIP participant, and `await detector.aclose()` in a `finally` block.
- **Read `category` instead of `isMachine`.** The `execute()` method returns an `AMDCompletedEvent`, not an `AMDPredictionEvent`.
- **Update prediction event fields.** `speechDurationMs` is now `speechDuration`, and `delayMs` is now `delay`. Both stay in milliseconds. `rawResponse` and `isMachine` no longer exist. The `reason` field is now a `voice.AMDReason` value, not free text.
- **Remove the old options.** These options no longer exist: `interruptOnMachine`, `humanSpeechThresholdMs`, `humanSilenceThresholdMs`, `noSpeechTimeoutMs`, `detectionTimeoutMs`, `waitUntilFinished`, `maxEndpointingDelayMs`, `prompt`, and `suppressCompatibilityWarning`. Use the [timeouts](#parameters) and the stage instructions.
- **Rename `machineSilenceThresholdMs`.** The option is now `machineSilenceThreshold`. The value stays in milliseconds.

## Additional resources

- **[AMD example (Python)](https://github.com/livekit/agents/blob/main/examples/telephony/amd.py)**: Outbound voice agent that places a call with multi-turn AMD and ends the job after a voicemail message.

- **[AMD example (Node.js)](https://github.com/livekit/agents-js/blob/main/examples/src/telephony/amd.ts)**: Outbound voice agent that places a call with multi-turn AMD and ends the job after a voicemail message.

- **[AMD with Twilio Connector (Python)](https://github.com/livekit/agents/blob/main/examples/telephony/amd_twilio_connector.py)**: The same outbound agent, with the call placed through Twilio and the Twilio Connector instead of a SIP trunk.

- **[AMD with Twilio Connector (Node.js)](https://github.com/livekit/agents-js/blob/main/examples/src/telephony/amd_twilio_connector.ts)**: The same outbound agent, with the call placed through Twilio and the Twilio Connector instead of a SIP trunk.

- **[DTMF and IVR navigation](https://docs.livekit.io/telephony/features/dtmf.md)**: Send and receive DTMF tones, and navigate IVR systems.

- **[Outbound calls](https://docs.livekit.io/telephony/making-calls/outbound-calls.md)**: Create SIP participants and place outbound calls that AMD can classify.
