LiveKit docs › Build Agents › Logic & Structure › Decisions

---

# Decisions

> Ask a decision model questions about the conversation, and act on the answers in your code or with guardrails.

## Overview

A [decision model](https://docs.livekit.io/agents/models/decision.md) answers questions about the conversation with a number or an option, not generated text. For example, it can check whether the caller asks to speak with a person, or rate how urgent the request is. Your agent's code reads the answers and acts on them.

Common uses for decision models include the following:

- **Routing and handoff**: Decide what the agent does next, such as a handoff to a person or to another agent.
- **Safety and rule gating**: Check that the user's input or the agent's next action follows your safety, compliance, and business rules.
- **Confirmation**: Check that the user agrees before an action that you can't undo, such as recording the call.
- **Classification**: Label or score the conversation, such as the caller's intent or urgency, so that your code can route the call, update a record, or alert a person.

### Decision models compared to LLMs

An LLM generates text. It writes the agent's replies and decides when to call tools. A decision model answers a question about the conversation with a probability, an option name, or a score, and your code acts on the answer. It runs in a separate request, so the agent's LLM context and tool list don't change.

Use a decision model for questions whose answers you can define in advance. Keep the following work with the LLM:

- **Tool arguments**: Values that come from the conversation, such as a date or an order number. To make sure the LLM calls a tool, a guardrail can [steer the reply](#steer) with a forced tool choice.
- **Replies to tool results**: Replies that depend on what a tool returns.
- **Open-ended reasoning**: Questions that don't have a fixed set of answers, such as how to solve the caller's problem.

Each request to a decision model adds cost and latency. If the LLM already handles a question correctly as part of its reply, you don't need a separate request for it.

## Question types

The type of a question sets the form of its answer, so choose the type that matches what your code does next. In code, each question is a decision object with a name, a prompt, and one of these types:

- **`Probability`**: A statement to check, such as "The caller asks to speak with a person." The answer is the probability, from 0 to 1, that the statement is true.
- **`Choice`**: A question and two or more named options, each with a description of when it applies, such as "What does the caller want?" with the options `booking`, `billing`, and `other`. The answer is the option name, such as `billing`.
- **`Score`**: A question and a list of two or more ordered levels, such as "How frustrated is the caller?" with the levels `Calm`, `Annoyed`, and `Angry`. The answer is the index of the level, starting at 0 for the first level. It can be a fraction: 1.5 is between `Annoyed` and `Angry`.

The model doesn't apply a threshold. Your code decides what each answer means. Test your prompts and thresholds with transcripts from your own use case.

## How it works

The following steps follow one question from your code to an action:

1. **Ask a question.** To ask whether the caller wants to talk to a person, create a `Probability` decision object with the statement "The caller asks to speak with a person." Give it a name that you choose, such as `handoff`. The answer comes back under that name.
2. **Send it with the conversation.** The `evaluate()` method sends the transcript and the question to the decision model.
3. **Get an answer.** The model returns a number from 0 to 1 for `handoff`, such as `0.97`.
4. **Act on the answer.** Your code compares the answer with a threshold you define and decides what the agent does next, such as a handoff to a human agent.

You can get answers in two ways:

- Your code calls [`evaluate()`](#evaluate) to ask the questions when it needs the answers, such as before a handoff or after the call ends. One call sends all of its questions to the model in one request.
- A [guardrail](#guardrails) asks your questions automatically at set points in every turn, such as when the user finishes speaking, so you don't call `evaluate()` yourself. Based on the answers, it can let the agent's reply continue, block the reply, or steer the agent to a different reply or action.

## Evaluate on demand

Call `evaluate()` when your code needs answers at a specific point, such as before a transfer or after the call ends. Use a decision model from [LiveKit Inference](https://docs.livekit.io/agents/models/decision.md#inference) or from a [provider plugin](https://docs.livekit.io/agents/models/decision.md#plugins), and call `evaluate()` with an input and a dictionary of decisions:

**Python**:

```python
from livekit.agents import inference, llm

decision_model = inference.DecisionModel("openai/gpt-6-luna-decisions")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
        "intent": llm.Choice(
            "What does the caller want?",
            options={
                "booking": "Make or change a reservation",
                "billing": "Ask about a charge or a refund",
                "other": "Anything else",
            },
        ),
        "frustration": llm.Score(
            "How frustrated is the caller?",
            levels=["Calm", "Annoyed", "Angry"],
        ),
    },
)

for name, result in response.results.items():
    print(name, result.value)

```

---

**Node.js**:

```typescript
import { inference, llm } from '@livekit/agents';

const decisionModel = new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    intent: new llm.Choice('What does the caller want?', {
      booking: 'Make or change a reservation',
      billing: 'Ask about a charge or a refund',
      other: 'Anything else',
    }),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

for (const [name, result] of Object.entries(response.results)) {
  console.log(name, result.value);
}

```

The loop prints output similar to the following:

```text
frustration 1.04
handoff 1.0
intent other

```

In Python, to run `evaluate()` outside an agent job, such as in a script or a test, wrap the code in `async with utils.http_context.open():`. Inside an [agent job](https://docs.livekit.io/agents/server/job.md), the framework opens the HTTP session for you.

### Input

The `input` argument accepts a string or a `ChatContext` object:

- **String**: The model receives the text as is.
- **Chat context**: The model receives a transcript of the `ChatContext` object, with one `role: text` line for each user and assistant message.

The transcript leaves out instructions, system messages, developer messages, tool calls, and non-text content.

Each request sends the full input and the prompt of each question. With a `ChatContext` input, the transcript gets longer as the conversation continues. A longer transcript increases the input token count. To send only the most recent messages, [truncate](https://docs.livekit.io/agents/logic/chat-context.md#truncating-a-context) a copy of the context.

### Audio input

Available in:
- [x] Node.js
- [x] Python

Some decision models can listen to a recording instead of reading a transcript. Use them to judge how something sounds, such as tone, frustration, or one speaker talking over another. A model accepts audio if its `capabilities.input_modalities` list (`capabilities.inputModalities` in Node.js) contains `"audio"`.

To send audio, pass the recording in the `audio` argument of `evaluate()`, as one `AudioFrame` object or a list of them. The model receives the frames combined into one frame. With audio, the `input` argument is optional. If you include it, the model reads the text together with the recording.

The [Hume plugin](https://docs.livekit.io/agents/models/decision/hume.md) provides an audio decision model. For its audio requirements, see [Audio and context](https://docs.livekit.io/agents/models/decision/hume.md#audio).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import hume

decision_model = hume.DecisionModel()

response = await decision_model.evaluate(
    audio=frames,
    input="A support call between a voice AI agent and a caller.",
    decisions={
        "frustrated": llm.Probability("Does the caller sound frustrated?"),
    },
)

```

---

**Node.js**:

```typescript
import { llm } from '@livekit/agents';
import * as hume from '@livekit/agents-plugin-hume';

const decisionModel = new hume.DecisionModel();

const response = await decisionModel.evaluate({
  audio: frames,
  input: 'A support call between a voice AI agent and a caller.',
  decisions: {
    frustrated: new llm.Probability('Does the caller sound frustrated?'),
  },
});

```

If a model doesn't accept audio, `evaluate()` raises a `ValueError` exception (throws an `Error` in Node.js) before it sends a request.

### Results and errors

Each answer is in the `results` field of the response, under the name you gave the question. Its `value` field holds the answer. A `Score` answer, and sometimes a `Choice` answer, also has a `probabilities` field with the model's confidence in each level or option.

A question can fail on its own, for example if the model declines to answer it. A failed question is missing from `results`, and its error message is in the `errors` field. The other questions still have answers. Check that an answer is there before you use it, and decide what your agent does when it isn't.

The following example reads the `frustration` result from the [`evaluate()` example](#evaluate). If the question failed, it prints the error message instead:

**Python**:

```python
frustration = response.results.get("frustration")
if frustration is None:
    print("frustration failed:", response.errors.get("frustration"))
else:
    print(frustration.value, frustration.probabilities)

```

---

**Node.js**:

```typescript
const frustration = response.results.frustration;
if (!frustration) {
  console.log('frustration failed:', response.errors.frustration);
} else if (frustration.kind === 'score') {
  console.log(frustration.value, frustration.probabilities);
}

```

The example prints the level index and the probability of each level:

```text
1.04 {0: 0.01, 1: 0.94, 2: 0.05}

```

A whole request can also fail, for example when the provider is unreachable. Then `evaluate()` raises an `APIError` exception in Python, or throws an `APIError` error in Node.js, and returns no results. To retry or switch to a backup model, see [Retries and timeouts](#retries) and [Fallback](#fallback).

#### Retries and timeouts

Use the `conn_options` argument (`connOptions` in Node.js) to set the per-attempt timeout and the retry behavior. It accepts an `APIConnectOptions` object.

### Evaluate during a session

You can call `evaluate()` while the agent talks with the user, for example to log when the caller asks for a person. To keep the agent from waiting for the answers, run `evaluate()` in a separate task. The agent replies as usual, and your code gets the answers a moment later.

The following example evaluates each turn in the [`on_user_turn_completed`](https://docs.livekit.io/agents/logic/nodes.md#on_user_turn_completed) node, which runs after the user finishes speaking. The node's `turn_ctx` argument doesn't include the new message yet, so the example adds it to a copy of the context:

**Python**:

```python
import asyncio
import logging

from livekit.agents import Agent, inference, llm

logger = logging.getLogger("agent")

DECISIONS = {
    "handoff": llm.Probability("The caller asks to speak with a person."),
}


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice assistant.")
        self._decision_model = inference.DecisionModel("openai/gpt-6-luna-decisions")
        # Keep a reference so that the task isn't garbage collected.
        self._decision_tasks: set[asyncio.Task] = set()

    async def on_user_turn_completed(
        self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage
    ) -> None:
        chat_ctx = turn_ctx.copy()
        chat_ctx.insert(new_message)

        task = asyncio.create_task(self._evaluate(chat_ctx))
        self._decision_tasks.add(task)
        task.add_done_callback(self._decision_tasks.discard)

    async def _evaluate(self, chat_ctx: llm.ChatContext) -> None:
        response = await self._decision_model.evaluate(input=chat_ctx, decisions=DECISIONS)
        handoff = response.results.get("handoff")
        if handoff and handoff.value > 0.8:
            logger.info("caller likely wants a human")

```

---

**Node.js**:

```typescript
import { inference, llm, log, voice } from '@livekit/agents';

const decisions = {
  handoff: new llm.Probability('The caller asks to speak with a person.'),
};

class Assistant extends voice.Agent {
  private decisionModel = new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' });

  constructor() {
    super({ instructions: 'You are a helpful voice assistant.' });
  }

  async onUserTurnCompleted(turnCtx: llm.ChatContext, newMessage: llm.ChatMessage): Promise<void> {
    const chatCtx = turnCtx.copy();
    chatCtx.insert(newMessage);

    // Don't await the evaluation, so that the reply doesn't wait for it.
    this.evaluate(chatCtx).catch((error) => log().warn({ error }, 'decision request failed'));
  }

  private async evaluate(chatCtx: llm.ChatContext): Promise<void> {
    const response = await this.decisionModel.evaluate({ input: chatCtx, decisions });
    const handoff = response.results.handoff;
    if (handoff && Number(handoff.value) > 0.8) {
      log().info('caller likely wants a human');
    }
  }
}

```

To change the agent's reply based on the answers, use a [guardrail](#guardrails) instead.

## Guardrails

Available in (BETA):
- [x] Node.js
- [x] Python

A guardrail asks your questions automatically at set points in every turn, so you don't call `evaluate()` yourself. Each check on a guardrail pairs a set of questions with a handler. The handler reads the answers and decides what the agent does next: let the reply continue, block it, or steer the agent to a different reply or action.

A check can run at three points in a turn:

| Check | When it runs | Handler can return |
| --- | --- | --- |
| `on_user_turn` (`onUserTurn` in Node.js) | After the user's turn ends, before the agent replies. | `BlockResponse`, `SteerResponse`, or `None` (`undefined` in Node.js). |
| `on_agent_sentence` (`onAgentSentence` in Node.js) | On each sentence of the agent's reply, before the agent speaks it. | `BlockResponse` or `None` (`undefined` in Node.js). |
| `on_agent_turn` (`onAgentTurn` in Node.js) | After each agent message. | Nothing. This check can't change the reply. |

Create the guardrail and register its checks before you call `session.start()`. The following example checks each user turn. If the caller is abusive, the handler returns a `BlockResponse` object, and the agent says a short message instead of its reply. If the caller is frustrated, the handler returns a `SteerResponse` object, which adds instructions to the reply for this turn:

**Python**:

```python
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, inference, llm
from livekit.agents.beta import (
    BlockResponse,
    DecisionGuardrail,
    GuardrailDecisionEvent,
    SteerResponse,
)

server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    session = AgentSession(
        stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
        llm=inference.LLM(model="google/gemma-4-31b-it"),
        tts=inference.TTS(model="fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a"),
    )

    guardrail = DecisionGuardrail(session, model="openai/gpt-6-luna-decisions")

    @guardrail.on_user_turn(
        decisions={
            "abusive": llm.Probability("The caller is abusive or threatening."),
            "frustration": llm.Score(
                "How frustrated is the caller?",
                # 0 = Calm, 1 = Annoyed, 2 = Angry
                levels=["Calm", "Annoyed", "Angry"],
            ),
        },
    )
    def before_reply(ev: GuardrailDecisionEvent) -> BlockResponse | SteerResponse | None:
        if ev.get("abusive", 0.0) > 0.8:
            return BlockResponse(say="I can't respond to that.")
        if ev.get("frustration", 0.0) >= 1.5:
            return SteerResponse("The caller is frustrated. Apologize first and keep the reply short.")
        return None

    await session.start(
        agent=Agent(instructions="You are a helpful voice assistant."),
        room=ctx.room,
    )

```

---

**Node.js**:

```typescript
import {
  type JobContext,
  ServerOptions,
  beta,
  cli,
  defineAgent,
  inference,
  llm,
  voice,
} from '@livekit/agents';
import { fileURLToPath } from 'node:url';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const session = new voice.AgentSession({
      stt: new inference.STT({ model: 'assemblyai/assemblyai-stt-3-7-realtime-agent' }),
      llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
      tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'fa4c9eb3dccc4806b382b40d61c6b10a' }),
    });

    const guardrail = new beta.DecisionGuardrail(session, {
      model: 'openai/gpt-6-luna-decisions',
    });

    guardrail.onUserTurn({
      decisions: {
        abusive: new llm.Probability('The caller is abusive or threatening.'),
        // 0 = Calm, 1 = Annoyed, 2 = Angry
        frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
      },
    })((ev) => {
      if (Number(ev.get('abusive', 0)) > 0.8) {
        return new beta.BlockResponse("I can't respond to that.");
      }
      if (Number(ev.get('frustration', 0)) >= 1.5) {
        return new beta.SteerResponse(
          'The caller is frustrated. Apologize first and keep the reply short.',
        );
      }
      return undefined;
    });

    await session.start({
      agent: new voice.Agent({ instructions: 'You are a helpful voice assistant.' }),
      room: ctx.room,
    });
  },
});

cli.runApp(new ServerOptions({ agent: fileURLToPath(import.meta.url) }));

```

For a complete agent that uses all three checks, see the decision guardrail example for [Python](https://github.com/livekit/agents/blob/main/examples/voice_agents/decision_guardrail.py) or [Node.js](https://github.com/livekit/agents-js/blob/main/examples/src/decision_guardrail.ts).

The `model` argument accepts a model ID for [LiveKit Inference](https://docs.livekit.io/agents/models/decision.md#inference) or a `DecisionModel` object from a [plugin](https://docs.livekit.io/agents/models/decision.md#plugins).

### Checks

The `on_user_turn` check runs on spoken turns and on [text input](https://docs.livekit.io/agents/multimodality/text.md). In code, a call to `generate_reply()` or `session.run()` with the `user_input` argument (`userInput` in Node.js) also counts as a user turn. The check runs after the [`on_user_turn_completed`](https://docs.livekit.io/agents/logic/nodes.md#on_user_turn_completed) node.

The `on_agent_sentence` check evaluates the agent's reply so far, ending with the new sentence, so write its prompts about the last sentence.

#### Options

Each check takes the following options:

- **`decisions`** _(dict[str, Decision])_: The questions to ask, keyed by name. The model evaluates them together in one request.

- **`input`** _(str)_ (optional) - Default: `"turn"`: The text that the decision model evaluates. The value `"turn"` sends only the current turn or reply. The value `"history"` also sends the conversation before it.

- **`on_error`** _(str)_ (optional) - Default: `"allow"`: What happens when the check fails. The value `"allow"` continues the reply, and the value `"block"` stops it. Not available for `on_agent_turn`. In Node.js, use `onError`.

- **`eager`** _(bool)_ (optional) - Default: `True`: Evaluates the turn while the user speaks, so the answer is usually ready when the user stops. Available for `on_user_turn` only.

Each check sends its own request. To keep the number of requests low, put related questions in one check.

#### Turn a check on or off

To turn a check off during a session, call `update_options()` (`updateOptions()` in Node.js) with the check's handler and `enabled` set to `false`. To turn it on again, set `enabled` to `true`. You can call it from any handler, including the check's own handler. The following example turns a check off after the caller confirms their identity:

**Python**:

```python
@guardrail.on_user_turn(
    decisions={"verified": llm.Probability("The caller confirmed their identity.")},
)
def check_identity(ev: GuardrailDecisionEvent) -> None:
    if ev.get("verified", 0.0) > 0.9:
        guardrail.update_options(check_identity, enabled=False)
    return None

```

---

**Node.js**:

```typescript
function checkIdentity(ev: beta.GuardrailDecisionEvent): undefined {
  if (Number(ev.get('verified', 0)) > 0.9) {
    guardrail.updateOptions(checkIdentity, { enabled: false });
  }
  return undefined;
}

guardrail.onUserTurn({
  decisions: { verified: new llm.Probability('The caller confirmed their identity.') },
})(checkIdentity);

```

`update_options()` can also change the check's other [options](#check-options): `decisions`, `input`, and `on_error` (`onError` in Node.js). Options that you leave out keep their current values.

### Handlers

A handler is the function that you register with a check. It runs when the check's answers arrive, reads them, and returns what the agent does with the reply:

- **`BlockResponse`**: Stops the reply. From `on_user_turn`, the agent doesn't reply to the turn. From `on_agent_sentence`, the agent stops at the blocked sentence. A tool call that the LLM made before the block still runs.
- **`SteerResponse`**: Changes the reply for this turn only. Available from `on_user_turn` only. For more information, see [Steer the reply](#steer).
- **`None`** (`undefined` in Node.js): Lets the reply continue.

`BlockResponse` takes an optional message that the agent speaks instead of the reply. Pass it in the `say` argument in Python, or as the first argument in Node.js. The agent doesn't speak the message if the user interrupts it. The turn ends after the message. To transfer the caller or look something up, return a [`SteerResponse`](#steer) object instead.

The handler gets the answers in its `ev` argument. To read an answer, call `ev.get()` with the question's name and a default value, such as `0.0`. The handler runs only when every question in the check has an answer. If a question fails, the check fails, and the `on_error` [option](#check-options) applies.

A guardrail belongs to the session, so its checks keep running after a [handoff](https://docs.livekit.io/agents/logic/agents-handoffs.md) to another agent. To run a check for one agent only, return early when a different agent is active.

The following handler runs only for `SupportAgent`, and blocks the reply if the caller is abusive:

**Python**:

```python
@guardrail.on_user_turn(
    decisions={"abusive": llm.Probability("The caller is abusive or threatening.")},
)
def check_turn(ev: GuardrailDecisionEvent) -> BlockResponse | None:
    if not isinstance(session.current_agent, SupportAgent):
        return None
    if ev.get("abusive", 0.0) > 0.8:
        return BlockResponse(say="I can't respond to that.")
    return None

```

---

**Node.js**:

```typescript
function checkTurn(ev: beta.GuardrailDecisionEvent): beta.BlockResponse | undefined {
  if (!(session.currentAgent instanceof SupportAgent)) {
    return undefined;
  }
  if (Number(ev.get('abusive', 0)) > 0.8) {
    return new beta.BlockResponse("I can't respond to that.");
  }
  return undefined;
}

guardrail.onUserTurn({
  decisions: { abusive: new llm.Probability('The caller is abusive or threatening.') },
})(checkTurn);

```

A handler is a synchronous function. The reply waits for it, so keep its work short. For async work before a reply, use the [`on_user_turn_completed`](https://docs.livekit.io/agents/logic/nodes.md#on_user_turn_completed) node. If you register an async function, the registration raises a `TypeError` exception (throws a `TypeError` in Node.js).

### Steer the reply

Steering changes how the agent replies to the user's turn, without stopping the reply. A handler can give the LLM extra instructions, run tools before the LLM replies, or make the LLM call a specific tool. For example, it can tell the LLM to apologize to a frustrated caller, or start a transfer when the caller asks for a person.

To steer the reply, return a `SteerResponse` object from an `on_user_turn` handler. Set one or more of its fields:

- **`instructions`** _(str)_ (optional): Extra instructions for the LLM, for this reply only. This is the first argument. In Node.js, you can also pass an object with the fields.

- **`tool_calls`** _(str | list[str] | dict[str, dict])_ (optional): Tools that run before the LLM replies, without an LLM request. Pass a tool name, a list of tool names, or a dictionary that maps each tool name to its arguments. In Node.js, use `toolCalls`.

- **`tool_choice`** _(str)_ (optional): The name of one tool that the LLM must call in its first step. The LLM writes the arguments. In Node.js, use `toolChoice`.

Use `tool_calls` when your code knows the arguments, and `tool_choice` when the LLM must get them from the conversation.

If you set all three fields, the tools in `tool_calls` run first. Then the LLM replies with the instructions and calls the `tool_choice` tool.

The following example starts a warm transfer when the caller asks for a person, and makes the LLM look up a booking when the caller asks about one. The `transfer_to_human` tool (`transferToHuman` in Node.js) runs [`WarmTransferTask`](https://docs.livekit.io/agents/prebuilt/tasks/warm-transfer.md), as in the [warm transfer example](https://github.com/livekit/agents/tree/main/examples/warm-transfer). Both tools must be tools of the active agent:

**Python**:

```python
@guardrail.on_user_turn(
    decisions={
        "wants_person": llm.Probability("The caller asks to speak with a person."),
        "booking_question": llm.Probability("The caller asks about an existing booking."),
    },
)
def route(ev: GuardrailDecisionEvent) -> SteerResponse | None:
    if ev.get("wants_person", 0.0) > 0.8:
        # The transfer_to_human tool runs before the LLM replies. It speaks its own hold message
        # and returns nothing, so the LLM doesn't reply.
        return SteerResponse(tool_calls="transfer_to_human")
    if ev.get("booking_question", 0.0) > 0.8:
        # The LLM must call look_up_booking and writes the arguments itself.
        return SteerResponse(tool_choice="look_up_booking")
    return None

```

---

**Node.js**:

```typescript
guardrail.onUserTurn({
  decisions: {
    wantsPerson: new llm.Probability('The caller asks to speak with a person.'),
    bookingQuestion: new llm.Probability('The caller asks about an existing booking.'),
  },
})((ev) => {
  if (Number(ev.get('wantsPerson', 0)) > 0.8) {
    // The transferToHuman tool runs before the LLM replies. It speaks its own hold message
    // and returns nothing, so the LLM doesn't reply.
    return new beta.SteerResponse({ toolCalls: 'transferToHuman' });
  }
  if (Number(ev.get('bookingQuestion', 0)) > 0.8) {
    // The LLM must call lookUpBooking and writes the arguments itself.
    return new beta.SteerResponse({ toolChoice: 'lookUpBooking' });
  }
  return undefined;
});

```

The tools in `tool_calls` run concurrently, the same way as tool calls from the LLM. A tool can also [hand off](https://docs.livekit.io/agents/logic/agents-handoffs.md) to another agent, so a handler can hand off without an LLM request.

After the tools in `tool_calls` run, the LLM replies only if a tool returns a result, or if you set `tool_choice`. If no tool returns a result, the agent doesn't reply, even if you set `instructions`. To get a reply, return a short confirmation from the tool.

#### Confirm before an action

A decision can read the caller's answer to a yes-or-no question. The handler then runs the action only on a clear yes. Ask two questions, one for yes and one for no, so that the handler can tell a no from an unclear answer, such as a question back to the agent. Turn the check on only while the question is open, so that a yes to something else doesn't start the action. Set `input` to `"history"`, so that the model sees the question with the answer.

The following example records the call only after the caller agrees. The `start_recording` tool (`startRecording` in Node.js) returns a short result, so the LLM tells the caller that recording started:

**Python**:

```python
@guardrail.on_user_turn(
    decisions={
        "agrees": llm.Probability("The caller agrees to have the call recorded."),
        "refuses": llm.Probability("The caller refuses to have the call recorded."),
    },
    input="history",
)
def confirm_recording(ev: GuardrailDecisionEvent) -> SteerResponse | None:
    if ev.get("agrees", 0.0) > 0.9:
        guardrail.update_options(confirm_recording, enabled=False)
        return SteerResponse(tool_calls="start_recording")
    if ev.get("refuses", 0.0) > 0.8:
        guardrail.update_options(confirm_recording, enabled=False)
        return SteerResponse("The caller declined recording. Don't ask again.")
    # The answer isn't clear. The check stays on, and the LLM replies as usual.
    return None

# Start with the check off. Turn it on when the agent asks for consent.
guardrail.update_options(confirm_recording, enabled=False)

```

---

**Node.js**:

```typescript
function confirmRecording(ev: beta.GuardrailDecisionEvent): beta.SteerResponse | undefined {
  if (Number(ev.get('agrees', 0)) > 0.9) {
    guardrail.updateOptions(confirmRecording, { enabled: false });
    return new beta.SteerResponse({ toolCalls: 'startRecording' });
  }
  if (Number(ev.get('refuses', 0)) > 0.8) {
    guardrail.updateOptions(confirmRecording, { enabled: false });
    return new beta.SteerResponse("The caller declined recording. Don't ask again.");
  }
  // The answer isn't clear. The check stays on, and the LLM replies as usual.
  return undefined;
}

guardrail.onUserTurn({
  decisions: {
    agrees: new llm.Probability('The caller agrees to have the call recorded.'),
    refuses: new llm.Probability('The caller refuses to have the call recorded.'),
  },
  input: 'history',
})(confirmRecording);

// Start with the check off. Turn it on when the agent asks for consent.
guardrail.updateOptions(confirmRecording, { enabled: false });

```

The example starts with the check off. Turn it on from the code that asks for consent, such as a tool, by calling `update_options()` with `enabled` set to `true`. For more information, see [Turn a check on or off](#update-options).

The threshold for a yes is higher than the threshold for a no, because the action can't be undone. Tune both thresholds with transcripts from your own calls.

### Latency and failures

A check can delay the agent's reply, because the reply waits for the check's answer. The delay depends on the check:

- **User turn**: By default, the check starts while the user is still speaking, so its answer is usually ready when the user stops. To change this, see the `eager` [check option](#check-options).
- **Agent sentence**: The agent waits for the check on the first sentence before it starts to speak. It checks later sentences while it speaks the earlier ones.

A check never delays the reply for more than 1 second by default. A steered turn doesn't use [preemptive generation](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation), so its reply starts later than a reply that isn't steered.

The `on_error` option applies when a check fails. A check fails in these cases:

- The request fails or times out.
- A decision in the check has no result.
- The handler raises an error or returns a value that its check doesn't support.
- The handler returns a `SteerResponse` that the reply can't apply.

With the default `"allow"`, a slow or unavailable decision model lets every reply continue. Use `"block"` for checks that protect safety or compliance rules.

### Limitations

The guardrail has the following limitations:

- A session can have only one guardrail. If you create a second guardrail for the same session, the constructor raises an error.
- The `on_agent_sentence` check doesn't run on text that the agent speaks with `session.say()`, or on replies from a [realtime model](https://docs.livekit.io/agents/models/realtime.md).
- With a realtime model, the `on_user_turn` check runs only if [turn detection](https://docs.livekit.io/agents/logic/turns.md) runs in your agent, not in the model. The check needs a transcript of the turn, so add an STT model to the session. For a turn without text, the `on_error` option applies.
- With a realtime model, `SteerResponse` doesn't support `tool_calls`. The `instructions` and `tool_choice` fields apply.

## Fallback

A fallback keeps your questions answered when a provider fails. If a whole request fails, for example because the provider is unreachable, the request moves to the next decision model. If the model answers but returns errors for some questions, the request doesn't fail. You get those errors in the `errors` field, and the request doesn't move to another model.

With LiveKit Inference, use the `fallback` argument to give a list of model IDs to try in order. LiveKit Inference tries them in the same request. If you don't set `fallback`, LiveKit Inference uses its default fallback for the model. To turn off the default, pass an empty list.

**Python**:

```python
decision_model = inference.DecisionModel(
    "openai/gpt-6-luna-decisions",
    fallback=["google/gemini-decision-1"],
)

```

---

**Node.js**:

```typescript
const decisionModel = new inference.DecisionModel({
  model: 'openai/gpt-6-luna-decisions',
  fallback: ['google/gemini-decision-1'],
});

```

To fall back to a model from a [plugin](https://docs.livekit.io/agents/models/decision.md#plugins), use `llm.DecisionModelFallbackAdapter` with a list of decision models in priority order. The adapter skips a model after a failed request and tries it again in the background until it recovers.

**Python**:

```python
from livekit.agents import inference, llm
from livekit.plugins import microsoft_ai

decision_model = llm.DecisionModelFallbackAdapter(
    [
        inference.DecisionModel("openai/gpt-6-luna-decisions"),
        microsoft_ai.DecisionModel(),
    ]
)

```

---

**Node.js**:

```typescript
import { inference, llm } from '@livekit/agents';
import * as azure from '@livekit/agents-plugin-azure';

const decisionModel = new llm.DecisionModelFallbackAdapter({
  models: [
    new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' }),
    new azure.DecisionModel(),
  ],
});

```

In Node.js, the Microsoft AI decision model is in the Azure plugin.

The `attempt_timeout` argument of the adapter (`attemptTimeoutMs` in Node.js) sets the timeout for each request to a model. The default is 1 second (`1000` milliseconds in Node.js). Set it from the latency of your slowest model, because the adapter marks a model that answers after the timeout as unavailable. For a guardrail, set it below 1 second, the time limit of a check.

Probabilities and scores from different models aren't calibrated to each other. A threshold that you tune for one model can give different results with another model. The `model` and `provider` fields of the `DecisionResponse` object name the model that answered.

A guardrail uses fallback in the same way. Pass a model ID to use the LiveKit Inference default fallback, or pass a fallback model as the guardrail's `model` argument.

For fallback for other model types, see [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies.md).

## Metrics

Each decision model emits a `metrics_collected` event with a `DecisionMetrics` object after each request that returns a response. The metrics include the request duration, the token counts, and the model and provider names.

**Python**:

```python
from livekit.agents.metrics import DecisionMetrics


def on_metrics(metrics: DecisionMetrics) -> None:
    print(metrics.duration, metrics.input_tokens, metrics.output_tokens)


decision_model.on("metrics_collected", on_metrics)

```

---

**Node.js**:

```typescript
decisionModel.on('metrics_collected', (metrics) => {
  console.log(metrics.durationMs, metrics.inputTokens, metrics.outputTokens);
});

```

With a guardrail, get the model from the `guardrail.model` property.

For more information on model metrics, see [Metrics and usage data](https://docs.livekit.io/testing/observability/data.md#metrics).

## Additional resources

The following topics cover decision models, pipeline nodes, and the chat context.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Decision models available through LiveKit Inference and plugins.

- **[Pipeline nodes and hooks](https://docs.livekit.io/agents/logic/nodes.md)**: Customize agent behavior with `on_user_turn_completed` and other nodes.

- **[Chat context](https://docs.livekit.io/agents/logic/chat-context.md)**: Manage the conversation history that decision models evaluate.

---

This document was rendered at 2026-12-24T14:31:35.348Z.
For the latest version of this document, see [https://docs.livekit.io/agents/logic/decisions.md](https://docs.livekit.io/agents/logic/decisions.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).