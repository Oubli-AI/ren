LiveKit docs › Build Agents › Partner spotlight › OpenAI › GPT-Live

---

# OpenAI GPT-Live

> How to use the OpenAI GPT-Live full-duplex model with LiveKit Agents.

## Overview

GPT-Live is a full-duplex voice model from OpenAI. It listens and speaks at the same time, and it decides when each turn starts and stops. Under the default `responses` [delegation](#delegation-modes), it sends its reasoning and tool work to a backend [Responses](https://docs.livekit.io/agents/models/llm/openai.md#responses-api) model.

The plugin implements GPT-Live as a [duplex model](https://docs.livekit.io/agents/models/realtime.md#duplex-models), and an adapter presents it to the framework as a [realtime model](https://docs.livekit.io/agents/models/realtime.md). Pass it to `AgentSession` in place of an LLM.

GPT-Live is available in LiveKit Agents through [LiveKit Inference](#inference) and the [OpenAI plugin](#plugin). With LiveKit Inference, you use your LiveKit Cloud credentials instead of a separate OpenAI API key, and LiveKit Cloud bills you for usage. Use the plugin instead if you want to manage your own billing or use OpenAI hosted tools.

GPT-Live differs from the [OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md) in these ways:

- **Server-driven.** No client event creates, cancels, or truncates a response. The model starts and ends its own turns.
- **Model-controlled barge-in.** GPT-Live listens while it speaks, and it decides when to stop. The framework can stop the audio it plays to the user, but the model keeps talking until it stops on its own.
- **Delegated reasoning.** The voice model handles the conversation. A separate backend model handles the reasoning and decides which tools to call.
- **Append-only context.** You can load a conversation before the session starts, and append new items after it starts. You can't change or delete an item.
- **No realtime hybrid.** GPT-Live has no text-only response modality, so you can't pair it with a [TTS plugin](https://docs.livekit.io/agents/models/tts.md) in a [realtime hybrid](https://docs.livekit.io/agents/models/realtime.md#separate-tts) setup.
- **Audio only.** The plugin doesn't support video or image input, including to the backend model, even when that model supports images on its own.
- **Split instructions.** The voice model and the backend model take separate instruction sets, so a turn-based agent's prompt doesn't carry over unchanged. See [Prompting GPT-Live](https://developers.openai.com/api/docs/guides/live-prompting) in the OpenAI documentation.

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#realtime) to access GPT-Live without a separate OpenAI API key.

The following table lists the GPT-Live models available through LiveKit Inference.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model name | Model ID | EU endpoint |
| ---------- | -------- | ------ |
| GPT-Live 1.1 | `openai/gpt-live-1.1` |  |
| GPT-Live 1 | `openai/gpt-live-1` **DEPRECATED** (retires June 1, 2027; use `openai/gpt-live-1.1`) | ✓ |

### Usage

Use the `DuplexModel` class from the `inference` module to run GPT-Live through LiveKit Inference. In Python, pass `delegation` and `responses_options` through `extra_kwargs`. In Node.js, pass `delegation` and `responsesOptions` through `modelOptions`. You can use this model in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.DuplexModel(
        model="openai/gpt-live-1",
        voice="marin",
        extra_kwargs={
            # backend Responses model that handles the reasoning and the tool calls
            "responses_options": {
                "model": "gpt-5.6-luna",
                "instructions": "Use tools when current information is required.",
            },
        },
    ),
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.DuplexModel({
    model: 'openai/gpt-live-1',
    voice: 'marin',
    modelOptions: {
      // backend Responses model that handles the reasoning and the tool calls
      responsesOptions: {
        model: 'gpt-5.6-luna',
        instructions: 'Use tools when current information is required.',
      },
    },
  }),
});

```

Authentication uses your LiveKit Cloud credentials. Set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your `.env` file, or pass `api_key` and `api_secret` directly. In Node.js, these parameters are `apiKey` and `apiSecret`.

### Parameters

The following are the main parameters for configuring GPT-Live with LiveKit Inference. For a complete list, see the API reference for [Python](https://docs.livekit.io/reference/python/livekit/agents/inference/realtime/index.html) and [Node.js](https://docs.livekit.io/reference/agents-js/interfaces/agents.inference.DuplexModelOptions.html).

- **`model`** _(string)_: The model to use: `openai/gpt-live-1` or `openai/gpt-live-1.1`.

- **`voice`** _(string)_ (optional) - Default: `'marin'`: Voice for speech output. You can't change it after the session starts.

- **`extra_kwargs`** _(OpenAIDuplexOptions)_ (optional): GPT-Live options. Set `delegation` to `responses`, which is the default, or to `client`, as described in [Delegation](#delegation-modes). Set `responses_options` to configure the backend model, as described in [Backend model options](#responses-options).

In Node.js, use `modelOptions`.

- **`provider`** _(string)_ (optional): Deprecated. Support for provider pinning ends on **March 1, 2027**. Omit `provider` to let LiveKit route requests and use fallback providers. See [provider pinning deprecation](https://docs.livekit.io/agents/models/inference.md#provider-pinning) for migration guidance.

- **`api_key`** _(string)_ (optional): LiveKit API key. Defaults to the `LIVEKIT_API_KEY` environment variable.

In Node.js, use `apiKey`.

- **`api_secret`** _(string)_ (optional): LiveKit API secret. Defaults to the `LIVEKIT_API_SECRET` environment variable.

In Node.js, use `apiSecret`.

### String descriptors

As a shortcut, you can also pass the [model ID](#inference) directly to the `llm` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="openai/gpt-live-1",
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
  llm: 'openai/gpt-live-1',
});

```

> ℹ️ **Note**
> 
> `openai/gpt-live-1.1` doesn't work as a string descriptor yet. Use the [`DuplexModel` class](#usage) instead.

## Plugin

Use the OpenAI plugin to connect directly to GPT-Live with your own OpenAI API key.

Available in:
- [x] Node.js
- [x] Python

### Installation

GPT-Live is part of the OpenAI plugin:

**Python**:

```shell
uv add "livekit-agents[openai]~=1.8"

```

---

**Node.js**:

```shell
pnpm add "@livekit/agents-plugin-openai@1.x"

```

### Authentication

The OpenAI plugin requires an [OpenAI API key](https://platform.openai.com/api-keys) on a paid usage tier. GPT-Live isn't available on the Free tier.

Set `OPENAI_API_KEY` in your `.env` file.

### Usage

Use `GPTLiveModel` within an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import openai

session = AgentSession(
    llm=openai.realtime.GPTLiveModel(
        voice="marin",
        # backend Responses model that handles the reasoning and the tool calls
        responses_options={
            "model": "gpt-5.6-luna",
            "instructions": "Use tools when current information is required.",
        },
    ),
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
  llm: new openai.realtime.GPTLiveModel({
    voice: 'marin',
    // backend Responses model that handles the reasoning and the tool calls
    responsesOptions: {
      model: 'gpt-5.6-luna',
      instructions: 'Use tools when current information is required.',
    },
  }),
});

```

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the plugin reference links in the [Additional resources](#additional-resources) section.

- **`model`** _(str)_ (optional) - Default: `gpt-live-1`: GPT-Live voice model slug.

- **`voice`** _(str | dict)_ (optional) - Default: `marin`: Voice for speech output: a name such as `marin`, or `{"id": "voice_..."}` for a custom voice that your account can use. You can't change it after the session starts.

- **`delegation`** _(Literal['responses', 'client'])_ (optional) - Default: `responses`: The destination for delegated work. You can't change it after the session starts. See [Delegation](#delegation-modes).

- **`responses_options`** _(ResponsesDelegationOptions)_ (optional): Settings for the backend [Responses](https://docs.livekit.io/agents/models/llm/openai.md#responses-api) model, used with `responses` delegation. See [Backend model options](#responses-options).

- **`api_key`** _(str)_ - Environment: `OPENAI_API_KEY`: OpenAI API key.

- **`max_session_duration`** _(float | None)_ (optional): Seconds before the plugin opens a new connection. The new connection receives the full conversation again, and the model continues from the point where the connection stopped.

## Backend model options

Under `responses` delegation, GPT-Live sends delegated work to a backend Responses model, which you configure with `responses_options`. With the plugin, pass it to `GPTLiveModel`. With LiveKit Inference, pass it inside `extra_kwargs`. In Node.js, use `responsesOptions`, inside `modelOptions` for LiveKit Inference.

The `responses_options` dictionary accepts the following keys. Only `model` has a default. LiveKit Agents leaves out every other key you don't set, so the OpenAI default for that key applies. For those defaults, see the [Responses API reference](https://developers.openai.com/api/docs/api-reference/responses/create) in the OpenAI documentation.

| Key | Type | Notes |
| --- | --- | --- |
| model | `str` | Responses model slug. Defaults to `gpt-5.6-luna`. With LiveKit Inference, use an OpenAI LLM that LiveKit Inference serves. |
| instructions | `str` | Instructions for the backend model, separate from the voice model's. See [Voice and backend instructions](#model-instructions). |
| tool_choice | `ToolChoice | None` | Whether the backend model must call a tool: `auto`, `required`, `none` (call no tool), or a named tool. Python's `None` is not the same as `none`: it sends `auto`. |
| parallel_tool_calls | `bool` | Whether the backend model can request more than one tool call at a time. |
| reasoning | `Reasoning` | Responses reasoning settings, such as `{"effort": "medium"}`. |
| text | `ResponseTextConfigParam` | Responses text settings, such as `{"verbosity": "low"}`. |
| service_tier | `Literal['auto', 'default', 'flex', 'priority']` | Latency and pricing tier for the backend request. With LiveKit Inference, leave it unset or set it to `default`. |
| max_output_tokens | `int` | Upper bound on the tokens one backend response generates. Minimum `16`. |

## Voice and backend instructions

Two sets of instructions configure GPT-Live, and you can't change either set after the session starts:

- **The voice model** takes the agent's `instructions`: how to converse, when to delegate, and what to say while the work is underway. Set them on the `Agent`. `GPTLiveModel` has no `instructions` parameter.
- **The backend model** takes the `instructions` key of `responses_options`: how to handle delegated work, which tools to use, and what to hand back to the voice model.

The voice model doesn't see the tools, so don't describe them in the persona. Say which requests to delegate and which to answer directly. Without that, the model delegates small talk, or tries to answer a question it has no information about.

> ❗ **Prompting GPT-Live**
> 
> GPT-Live needs a different prompt shape than a turn-based model: the persona, the delegation rules, and the backend procedure each live in a different place. If you're adapting an existing agent, read [Prompting GPT-Live](https://developers.openai.com/api/docs/guides/live-prompting) in the OpenAI documentation before you reuse its instructions.

**Python**:

```python
from livekit.agents import Agent
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            # voice persona: the top-level GPT-Live instructions
            instructions=(
                "You are a helpful voice assistant for an online furniture store. "
                "Keep replies short and conversational. "
                "Ask before taking any external action. "
                # when to delegate, and what to say while the work is underway
                "Delegate any question about an order, a delivery, or a price, and say "
                "what you're checking while you wait. Answer greetings, small talk, and "
                "questions about the store yourself."
            ),
            llm=openai.realtime.GPTLiveModel(
                responses_options={
                    "instructions": (
                        "You handle the work the voice model delegates. Use tools when "
                        "current information is required, and answer with a short result "
                        "the voice model can read out."
                    ),
                },
            ),
        )

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

class Assistant extends voice.Agent {
  constructor() {
    super({
      // voice persona: the top-level GPT-Live instructions
      instructions:
        'You are a helpful voice assistant for an online furniture store. ' +
        'Keep replies short and conversational. ' +
        'Ask before taking any external action. ' +
        // when to delegate, and what to say while the work is underway
        'Delegate any question about an order, a delivery, or a price, and say ' +
        "what you're checking while you wait. Answer greetings, small talk, and " +
        'questions about the store yourself.',
      llm: new openai.realtime.GPTLiveModel({
        responsesOptions: {
          instructions:
            'You handle the work the voice model delegates. Use tools when ' +
            'current information is required, and answer with a short result ' +
            'the voice model can read out.',
        },
      }),
    });
  }
}

```

If you set new instructions mid-session, the plugin raises a `RealtimeError` and the model continues to use the original persona. You can't replace the persona, but you can add standing rules during the session. See [Conversation context](#conversation-context).

## Tools

With the default `responses` delegation, the backend model handles tool calling. The framework runs your `@function_tool` methods in your agent process and sends each result back to the backend model. Once every call in a batch has a result, the backend model continues, and the voice model speaks the outcome on its own.

Delegated work doesn't block the conversation. The voice model keeps listening and speaking while the backend reasons and calls tools, so use the agent's `instructions` to tell it what to do in the meantime: acknowledge the request, give updates, or wait quietly for the result.

You can update the tools and the tool choice mid-session, but you can't update the voice or either set of instructions.

The backend model can also call the OpenAI [provider tools](https://docs.livekit.io/agents/logic/tools.md#provider-tools). These run on OpenAI's servers, not in your agent process. The available tools are `WebSearch`, `FileSearch`, and `CodeInterpreter`. Provider tools require the OpenAI plugin. LiveKit Inference doesn't support them. You can use provider tools and function tools together:

**Python**:

```python
from livekit.agents import Agent, RunContext
from livekit.agents.llm import function_tool
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant for an online furniture store.",
            llm=openai.realtime.GPTLiveModel(),
            tools=[openai.tools.WebSearch()],  # replace with any supported provider tool
        )

    @function_tool
    async def check_order_status(self, context: RunContext, order_id: str) -> str:
        """Check the delivery status of an order.

        Args:
            order_id: The order reference, such as A1042.
        """
        return f"Order {order_id} is shipped, arriving Thursday."

```

---

**Node.js**:

```typescript
import { llm, voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import { z } from 'zod';

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant for an online furniture store.',
      llm: new openai.realtime.GPTLiveModel(),
      tools: [
        new openai.tools.WebSearch(), // replace with any supported provider tool
        llm.tool({
          name: 'checkOrderStatus',
          description: 'Check the delivery status of an order.',
          parameters: z.object({
            orderId: z.string().describe('The order reference, such as A1042.'),
          }),
          execute: async ({ orderId }) => {
            return `Order ${orderId} is shipped, arriving Thursday.`;
          },
        }),
      ],
    });
  }
}

```

## Delegation

Delegation controls where the voice model sends its reasoning and tool work. You can't change the target after the session starts. There are two options:

- `responses` (default): a backend Responses model handles the reasoning and decides which tools to call. Your `@function_tool` methods still run in your agent process, and the plugin sends each result back to that model.
- `client`: your own code handles the reasoning instead of a backend model. This mode has no tool channel, so the plugin ignores `@function_tool` methods and logs a warning if you register any.

The plugin does not expose OpenAI Decisions delegation or session triggers.

### Client delegation

Choose `client` delegation when the reasoning belongs in your own code: your own LLM, your own retrieval stack, or a plain database lookup. No backend model runs, so nothing reaches a second OpenAI model.

The delegated work arrives as a `GPTLiveDelegation` on the duplex session's `delegation_created` event. The delegation has no task or arguments. It has only an ID, which you use to send your answer. Work out the request from the conversation: `Agent.chat_ctx` holds the turns so far, and `pending_transcript` holds the user's current turn, which hasn't reached the chat context yet.

This mode ignores `@function_tool` methods, so use your own code to produce the answer. Then send the answer back with `append_commentary` on [`Agent.duplex_session`](https://docs.livekit.io/agents/models/realtime.md#duplex-session), and pass the delegation ID. Commentary is one of three [context channels](#conversation-context), and it gives the model something to say now in its own words.

**Python**:

```python
from livekit.agents import Agent
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant for an online furniture store.",
            llm=openai.realtime.GPTLiveModel(delegation="client"),
        )

    async def on_enter(self) -> None:
        self.duplex_session.on("delegation_created", self._on_delegation)

    def _on_delegation(self, delegation: openai.realtime.GPTLiveDelegation) -> None:
        # the user's open turn is the newest part of the request
        answer = look_up_order(delegation.pending_transcript)
        self.duplex_session.append_commentary(answer, delegation_id=delegation.id)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const ORDERS: Record<string, string> = {
  A1042: 'shipped, arriving Thursday',
  B2231: 'still being packed',
};

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant for an online furniture store.',
      llm: new openai.realtime.GPTLiveModel({ delegation: 'client' }),
    });
  }

  async onEnter(): Promise<void> {
    const live = this.duplexSession;
    if (!(live instanceof openai.realtime.GPTLiveSession)) {
      throw new Error('Expected GPTLiveSession');
    }
    live.on('delegation_created', (delegation: openai.realtime.GPTLiveDelegation) => {
      // the user's open turn is the newest part of the request
      const asked = delegation.pendingTranscript;
      console.log(`model delegated while the user said: ${asked}`);
      const orderId = Object.keys(ORDERS).find((o) => asked.toUpperCase().includes(o));
      live.appendCommentary(
        orderId ? `Order ${orderId} is ${ORDERS[orderId]}.` : 'No matching order is on file.',
        { delegationId: delegation.id },
      );
    });
  }
}

```

Repeated `append_commentary` calls with the same `delegation_id` continue the same delegation instead of starting a new one, so you can report progress before the final answer. To pass information the model shouldn't say out loud, call `append_thinking` with the same ID.

## Conversation context

A `chat_ctx` that you pass before the session starts becomes the startup history. The service accepts a maximum of 128 messages and 8192 rendered tokens. It drops the oldest messages first:

**Python**:

```python
from livekit.agents import Agent, ChatContext

def prior_conversation() -> ChatContext:
    chat_ctx = ChatContext.empty()
    chat_ctx.add_message(role="user", content="Hi, I ordered a standing desk last week.")
    chat_ctx.add_message(
        role="assistant", content="Thanks for calling. I have your order A1042 on file."
    )
    return chat_ctx

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant for an online furniture store.",
            chat_ctx=prior_conversation(),
        )

```

---

**Node.js**:

```typescript
import { llm, voice } from '@livekit/agents';

function priorConversation(): llm.ChatContext {
  const chatCtx = llm.ChatContext.empty();
  chatCtx.addMessage({ role: 'user', content: 'Hi, I ordered a standing desk last week.' });
  chatCtx.addMessage({
    role: 'assistant',
    content: 'Thanks for calling. I have your order A1042 on file.',
  });
  return chatCtx;
}

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant for an online furniture store.',
      chatCtx: priorConversation(),
    });
  }
}

```

After the session starts, the startup history is append-only. The plugin appends new items for the model to read. If you change or delete an item, the plugin logs a warning and the model keeps the original.

To give the model information from outside the conversation, append it on one of the duplex session's three channels. Each channel takes a maximum of 500 tokens per append, and what you add doesn't reach [`session.history`](https://docs.livekit.io/agents/logic/chat-context.md):

**Python**:

```python
# thinking: silent context, which the model uses only if it becomes relevant
self.duplex_session.append_thinking("The caller is a Priority Plus member.")

# commentary: the model acts on this immediately, in its own words
self.duplex_session.append_commentary(
    "Tell the caller their delivery window just moved to Friday."
)

# instructions: developer guidance for the rest of the session
self.duplex_session.append_instructions("Confirm the delivery address before you book anything.")

```

---

**Node.js**:

```typescript
const live = this.duplexSession;
if (!(live instanceof openai.realtime.GPTLiveSession)) {
  throw new Error('Expected GPTLiveSession');
}

// thinking: silent context, which the model uses only if it becomes relevant
live.appendThinking('The caller is a Priority Plus member.');

// commentary: the model acts on this immediately, in its own words
live.appendCommentary('Tell the caller their delivery window just moved to Friday.');

// instructions: developer guidance for the rest of the session
live.appendInstructions('Confirm the delivery address before you book anything.');

```

Appended instructions tell the model what to do or say for the rest of the session. They don't replace the startup persona, which stays in place. A system or developer message that you add to the chat context goes to the same channel.

As a session approaches the context limit, GPT-Live compacts the conversation history itself and the connection continues. The plugin logs the context-window utilization at debug level with each usage update from the service.

## Turns and transcripts

GPT-Live streams audio continuously. The audio can include sounds such as laughter, which the model doesn't transcribe. The framework segments the continuous stream into turns. It uses an adaptive noise gate, which opens when the output is louder than the model's noise floor. This has two effects:

- **LiveKit Agents calculates the turn boundaries.** The model doesn't mark them. Each continuous stretch of output becomes one turn, and a pause shorter than about half a second doesn't split it.
- **Transcripts come after the audio.** A turn closes when the model's output goes quiet, and the conversation item for the turn arrives after the speech.

## Initiating speech

`generate_reply()` appends your instruction as commentary, not as a direct response or utterance. The model can refuse a request that doesn't fit the conversation.

If the model hasn't started speaking ten seconds after the request, the reply counts as refused. A newer request, a reconnect, or a closed session ends a pending reply the same way. The framework logs the failure, returns the agent to its listening state, and marks the returned `SpeechHandle` done with a `RealtimeError`. Call `exception()` after the handle is done to check whether the model answered:

**Python**:

```python
class Assistant(Agent):
    async def on_enter(self) -> None:
        handle = self.session.generate_reply(
            instructions=(
                "Greet the caller by picking up where the earlier conversation left off, "
                "and ask how you can help."
            )
        )
        await handle
        if handle.exception() is not None:
            logger.info("the model declined to greet the caller")

```

---

**Node.js**:

```typescript
class Assistant extends voice.Agent {
  async onEnter(): Promise<void> {
    const handle = this.session.generateReply({
      instructions:
        'Greet the caller by picking up where the earlier conversation left off, ' +
        'and ask how you can help.',
    });
    try {
      await handle.waitForPlayout();
    } catch {
      console.log('the model declined to greet the caller');
    }
  }
}

```

GPT-Live can't speak a script word for word. `session.say()` raises an error unless you attach a [TTS](https://docs.livekit.io/agents/models/tts.md) to the `AgentSession`. Even then, the model can speak at the same time as the TTS, and it never receives the TTS audio. If your app needs exact wording, use an [STT-LLM-TTS pipeline](https://docs.livekit.io/agents/models/pipelines.md) instead.

## Turn detection and interruption

The model controls turn detection and barge-in. It listens while it speaks, and it decides when to stop. The LiveKit [turn detection](https://docs.livekit.io/agents/logic/turns.md) options can't change that.

You can't stop the model, but you can stop playing its audio to the user:

- **Barge-in needs a VAD.** The `AgentSession` cuts playback with its own interruption detection, which needs a [VAD](https://docs.livekit.io/agents/logic/turns/vad.md). Pass one explicitly, because the session drops its default VAD for this model. Without a VAD, the agent plays until the model stops on its own.
- **The model doesn't know what the user heard.** When playback stops, the agent's history records only the part that played, but the model's context still holds the whole turn. GPT-Live doesn't support message truncation, so you can't correct it, and the model can refer to something the user never heard.

## Agent handoff

An [agent handoff](https://docs.livekit.io/agents/logic/agents-handoffs.md) can't reuse a GPT-Live connection. You can't change the voice or either set of instructions during a session. If you hand off to an agent with different instructions or a different chat context, the plugin starts a new session. The new session sends the conversation again as startup history, with the same limits: 128 messages and 8192 tokens. Tools are the exception. The plugin updates them in place, so a handoff that changes only the tools keeps the connection.

## Session controls

The duplex session has these other GPT-Live controls:

- `mute_input()` replaces microphone input with silence, and `unmute_input()` restores it. The model continues to generate speech while the input is muted.
- `append_instructions(text)`, `append_thinking(text)`, and `append_commentary(text)` are the three [context channels](#conversation-context): developer guidance, silent context, and something to say now. Each takes a maximum of 500 tokens.
- `session_id` is the service's ID for the current connection. It changes when the plugin reconnects.

## Pricing and usage

With the plugin, OpenAI prices the voice model by session duration and the backend model by token. For the current rate, see [Pricing](https://developers.openai.com/api/docs/pricing) in the OpenAI documentation. With LiveKit Inference, LiveKit Cloud bills you for usage. For rates, see [Realtime models](https://livekit.com/pricing/inference#realtime) on the pricing page. The plugin reports the two separately:

- The voice model reports its cumulative session seconds about once a minute, and the remainder when the session closes. The plugin emits each delta as the `session_duration` field of a `RealtimeModelMetrics` event.
- The backend model reports tokens for every response it completes. The plugin emits those as `LLMMetrics` under the backend model's name.

Read the totals from `session.usage`, as in the following shutdown callback:

**Python**:

```python
async def log_usage() -> None:
    # gpt-live reports its voice usage about once a minute, and the last of it only on close
    logger.info("usage: %s", session.usage)

ctx.add_shutdown_callback(log_usage)

```

---

**Node.js**:

```typescript
const logUsage = async () => {
  // gpt-live reports its voice usage about once a minute, and the last of it only on close
  console.log('usage:', session.usage);
};

ctx.addShutdownCallback(logUsage);

```

For more information, see [Metrics and usage data](https://docs.livekit.io/testing/observability/data.md#metrics).

## Additional resources

The following resources provide more information about using OpenAI GPT-Live with LiveKit Agents.

- **[Prompting GPT-Live](https://developers.openai.com/api/docs/guides/live-prompting)**: OpenAI's guide to writing the voice and backend instructions for GPT-Live.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and OpenAI.

- **[OpenAI Realtime API](https://docs.livekit.io/agents/models/realtime/openai.md)**: Use the OpenAI Realtime API, which supports video input and a text-only modality.

- **[OpenAI ecosystem overview](https://docs.livekit.io/agents/integrations/openai.md)**: Overview of the entire OpenAI and LiveKit Agents integration.

---

This document was rendered at 2026-12-24T14:31:38.992Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/gpt-live.md](https://docs.livekit.io/agents/models/realtime/gpt-live.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).