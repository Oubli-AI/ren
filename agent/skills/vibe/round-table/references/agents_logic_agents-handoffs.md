LiveKit docs › Build Agents › Logic & Structure › Agents & handoffs

---

# Agents and handoffs

> How to use agents and handoffs as part of a voice AI workflow.

## Overview

Agents are the core units of a voice AI [workflow](https://docs.livekit.io/agents/logic/workflows.md). They define the instructions, tools, and reasoning behavior that drive a conversation. An agent can transfer control to other agents when different logic or capabilities are required. Create separate agents when you need distinct reasoning behavior or tool access:

- **Different roles**: A moderator agent versus a coaching agent.
- **Model specialization**: A lightweight triage model before escalating to a larger one.
- **Different permissions**: An agent with payment API access versus one handling general inquiries.
- **Specialized contexts**: Agents optimized for particular conversation phases.

## Agents

Agents orchestrate the session flow — managing tools, reasoning steps, and control transfers between other agents or tasks.

### Defining an agent

Use `Agent.create` to define a custom agent with instructions, tools, and lifecycle hooks.

**Python**:

```python
from livekit.agents import Agent

class HelpfulAssistant(Agent):
    def __init__(self):
        super().__init__(instructions="You are a helpful voice AI assistant.")

    async def on_enter(self) -> None:
        await self.session.generate_reply(instructions="Greet the user and ask how you can help them.")

```

---

**Node.js**:

```ts
import { voice } from '@livekit/agents';

const helpfulAssistant = voice.Agent.create({
  instructions: 'You are a helpful voice AI assistant.',
  onEnter(ctx) {
    ctx.session.generateReply({
      instructions: 'Greet the user and ask how you can help them.',
    });
  },
});

```

You can also create an agent inline:

**Python**:

```python
agent = Agent(instructions="You are a helpful voice AI assistant.")

```

---

**Node.js**:

```ts
const agent = voice.Agent.create({
  instructions: 'You are a helpful voice AI assistant.',
});

```

### Setting the active agent

The **active** agent is the agent currently in control of the session. The initial agent is defined in the `AgentSession` constructor. You can change the active agent using the `update_agent` method in Python, or a handoff from a [tool call](#tool-handoff). You can read the active agent using the `current_agent` property.

Specify the initial agent in the `AgentSession` constructor:

**Python**:

```python
session = AgentSession(
    agent=CustomerServiceAgent()
    # ...
)

```

---

**Node.js**:

```ts
await session.start({
  agent: createCustomerServiceAgent(),
  room: ctx.room,
});

```

To set a new agent, use the `update_agent` method:

**Python**:

```python
session.update_agent(CustomerServiceAgent())

```

---

**Node.js**:

```ts
session.updateAgent(createCustomerServiceAgent());

```

### Agent handoffs

A **handoff** transfers session control from one agent to another. You can return a different agent from within a tool call to hand off control automatically. This allows the LLM to make decisions about when a handoff should occur. For more information, see [tool return value](https://docs.livekit.io/agents/logic/tools/definition.md#return-value).

**Python**:

```python
from livekit.agents import Agent, ChatContext, RunContext, function_tool

class CustomerServiceAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="""You are a friendly customer service representative. Help customers with
            general inquiries, account questions, and technical support. If a customer needs
            specialized help, transfer them to the appropriate specialist."""
        )

    async def on_enter(self) -> None:
        await self.session.generate_reply(instructions="Greet the user warmly and offer your assistance.")

    @function_tool()
    async def transfer_to_billing(self, context: RunContext):
        """Transfer the customer to a billing specialist for account and payment questions."""
        return BillingAgent(chat_ctx=self.chat_ctx), "Transferring to billing"

    @function_tool()
    async def transfer_to_technical_support(self, context: RunContext):
        """Transfer the customer to technical support for product issues and troubleshooting."""
        return TechnicalSupportAgent(chat_ctx=self.chat_ctx), "Transferring to technical support"

class BillingAgent(Agent):
    def __init__(self, chat_ctx: ChatContext | None = None):
        super().__init__(
            instructions="""You are a billing specialist. Help customers with account questions, 
            payments, refunds, and billing inquiries. Be thorough and empathetic.""",
            chat_ctx=chat_ctx
        )

    async def on_enter(self) -> None:
        await self.session.generate_reply(instructions="Introduce yourself as a billing specialist and ask how you can help with their account.")

class TechnicalSupportAgent(Agent):
    def __init__(self, chat_ctx: ChatContext | None = None):
        super().__init__(
            instructions="""You are a technical support specialist. Help customers troubleshoot 
            product issues, setup problems, and technical questions. Ask clarifying questions 
            to diagnose problems effectively.""",
            chat_ctx=chat_ctx
        )

    async def on_enter(self) -> None:
        await self.session.generate_reply(instructions="Introduce yourself as a technical support specialist and offer to help with any technical issues.")

```

---

**Node.js**:

```ts
import { voice, llm } from '@livekit/agents';

function createCustomerServiceAgent() {
  return voice.Agent.create({
    instructions: `You are a friendly customer service representative. Help customers with
      general inquiries, account questions, and technical support. If a customer needs
      specialized help, transfer them to the appropriate specialist.`,
    tools: [
      llm.tool({
        name: 'transferToBilling',
        description: 'Transfer the customer to a billing specialist for account and payment questions.',
        execute: async () => {
          return llm.handoff({
            agent: createBillingAgent(),
            returns: 'Transferring to billing',
          });
        },
      }),
      llm.tool({
        name: 'transferToTechnicalSupport',
        description: 'Transfer the customer to technical support for product issues and troubleshooting.',
        execute: async () => {
          return llm.handoff({
            agent: createTechnicalSupportAgent(),
            returns: 'Transferring to technical support',
          });
        },
      }),
    ],
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Greet the user warmly and offer your assistance.',
      });
    },
  });
}

function createBillingAgent() {
  return voice.Agent.create({
    instructions: `You are a billing specialist. Help customers with account questions,
      payments, refunds, and billing inquiries. Be thorough and empathetic.`,
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Introduce yourself as a billing specialist and ask how you can help with their account.',
      });
    },
  });
}

function createTechnicalSupportAgent() {
  return voice.Agent.create({
    instructions: `You are a technical support specialist. Help customers troubleshoot
      product issues, setup problems, and technical questions. Ask clarifying questions
      to diagnose problems effectively.`,
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Introduce yourself as a technical support specialist and offer to help with any technical issues.',
      });
    },
  });
}

```

> ℹ️ **Passing chat_ctx to agents**
> 
> In Python, a subclass that defines an `__init__` method must accept a `chat_ctx` parameter and forward it to `super().__init__()`. In Node.js, pass `chatCtx` in the `Agent.create` options object. For more details, see [context preservation](#context-preservation).

#### Chat history

When an agent handoff occurs, an `AgentHandoff` item (or `AgentHandoffItem` in Node.js) is added to the chat context with the following properties:

- `old_agent_id`: ID of the agent that was active before the handoff.
- `new_agent_id`: ID of the agent that took over session control after the handoff.

### Passing state

To store custom state within your session, use the `userdata` attribute. The type of `userdata` is up to you, but the recommended approach is to use a `dataclass` in Python or a typed interface in TypeScript.

**Python**:

```python
from livekit.agents import AgentSession
from dataclasses import dataclass

@dataclass
class MySessionInfo:
    user_name: str | None = None
    age: int | None = None

```

---

**Node.js**:

```ts
interface MySessionInfo {
  userName?: string;
  age?: number;
}

```

To add userdata to your session, pass it in the constructor. You must also specify the type of userdata on the `AgentSession` itself.

**Python**:

```python
session = AgentSession[MySessionInfo](
    userdata=MySessionInfo(),
    # ... tts, stt, llm, etc.
)

```

---

**Node.js**:

```ts
const session = new voice.AgentSession<MySessionInfo>({
  userData: { userName: 'Steve' },
  // ... vad, stt, tts, llm, etc.
});

```

Userdata is available as `session.userdata`, and is also available within function tools on the `RunContext`. The following example shows how to use userdata in an agent workflow that starts with the `IntakeAgent`.

**Python**:

```python
class IntakeAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="""You are an intake agent. Learn the user's name and age."""
        )
        
    @function_tool()
    async def record_name(self, context: RunContext[MySessionInfo], name: str):
        """Use this tool to record the user's name."""
        context.userdata.user_name = name
        return self._handoff_if_done()
    
    @function_tool()
    async def record_age(self, context: RunContext[MySessionInfo], age: int):
        """Use this tool to record the user's age."""
        context.userdata.age = age
        return self._handoff_if_done()
    
    def _handoff_if_done(self):
        if self.session.userdata.user_name and self.session.userdata.age:
            return CustomerServiceAgent()
        else:
            return None

class CustomerServiceAgent(Agent):
    def __init__(self):
        super().__init__(instructions="You are a friendly customer service representative.")

    async def on_enter(self) -> None:
        userdata: MySessionInfo = self.session.userdata
        await self.session.generate_reply(
            instructions=f"Greet {userdata.user_name} personally and offer your assistance."
        )

```

---

**Node.js**:

```ts
import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

function handoffIfDone(ctx: voice.RunContext<MySessionInfo>) {
  if (ctx.userData.userName && ctx.userData.age) {
    return llm.handoff({
      agent: createCustomerServiceAgent(),
      returns: 'Information collected, transferring to customer service',
    });
  }
  return 'Please provide both your name and age.';
}

function createIntakeAgent() {
  return voice.Agent.create<MySessionInfo>({
    instructions: "You are an intake agent. Learn the user's name and age.",
    tools: [
      llm.tool({
        name: 'recordName',
        description: 'Use this tool to record the user\'s name.',
        parameters: z.object({
          name: z.string(),
        }),
        execute: async ({ name }, { ctx }) => {
          ctx.userData.userName = name;
          return handoffIfDone(ctx);
        },
      }),
      llm.tool({
        name: 'recordAge',
        description: 'Use this tool to record the user\'s age.',
        parameters: z.object({
          age: z.number(),
        }),
        execute: async ({ age }, { ctx }) => {
          ctx.userData.age = age;
          return handoffIfDone(ctx);
        },
      }),
    ],
  });
}

function createCustomerServiceAgent() {
  return voice.Agent.create<MySessionInfo>({
    instructions: 'You are a friendly customer service representative.',
    onEnter(ctx) {
      const userData = ctx.session.userData;
      ctx.session.generateReply({
      instructions: `Greet ${userData.userName} personally and offer your assistance.`,
      });
    },
  });
}

```

## Context preservation

By default, each new agent or task starts with a fresh conversation history for their LLM prompt. This applies to both [tool-based handoffs](#tool-handoff) and `update_agent`. In either case, the new agent only sees its own instructions unless you explicitly pass conversation history using `chat_ctx`.

To include the prior conversation, set the `chat_ctx` parameter in the `Agent` or `AgentTask` constructor. You can either copy the prior agent's `chat_ctx`, or construct a new one based on custom business logic to provide the appropriate context. For example, see [Summarizing context](#summarizing-context) for a helper function that summarizes the prior conversation and passes it to the next agent.

When you pass `chat_ctx.copy()`, the copy includes any instructions in the chat context by default. You can remove them by passing the `exclude_instructions` parameter so only the conversation turns carry over, not the system prompt. See the following examples.

**Python**:

```python
from livekit.agents import ChatContext, function_tool, Agent

class TechnicalSupportAgent(Agent):
    def __init__(self, chat_ctx: ChatContext):
        super().__init__(
            instructions="""You are a technical support specialist. Help customers troubleshoot 
            product issues, setup problems, and technical questions.""",
            chat_ctx=chat_ctx
        )

class CustomerServiceAgent(Agent):
    # ...

    @function_tool()
    async def transfer_to_technical_support(self):
        """Transfer the customer to technical support for product issues and troubleshooting."""
        await self.session.generate_reply(instructions="Inform the customer that you're transferring them to the technical support team.")
        
        # Pass only the conversation turns, not the previous agent's instructions
        return TechnicalSupportAgent(chat_ctx=self.chat_ctx.copy(exclude_instructions=True))

```

---

**Node.js**:

```ts
import { voice, llm } from '@livekit/agents';

function createTechnicalSupportAgent(chatCtx: llm.ChatContext) {
  return voice.Agent.create({
    instructions: `You are a technical support specialist. Help customers troubleshoot
      product issues, setup problems, and technical questions.`,
    chatCtx,
  });
}

function createCustomerServiceAgent(chatCtx: llm.ChatContext) {
  return voice.Agent.create({
    // ... instructions, chatCtx, etc.
    chatCtx,
    tools: [
      llm.tool({
        name: 'transferToTechnicalSupport',
        description: 'Transfer the customer to technical support for product issues and troubleshooting.',
        execute: async (_, { ctx }) => {
          await ctx.session.generateReply({
            instructions: 'Inform the customer that you\'re transferring them to the technical support team.',
          });

          return llm.handoff({
            agent: createTechnicalSupportAgent(
              ctx.session.currentAgent.chatCtx.copy({ excludeInstructions: true }),
            ),
            returns: 'Transferring to technical support team',
          });
        },
      }),
    ],
  });
}

```

The complete conversation history for the session is always available in `session.history`. For a full reference on the `ChatContext` API, see [Chat context](https://docs.livekit.io/agents/logic/chat-context.md).

### Summarizing context

When the prior conversation is long, summarize it before handoff to keep the next agent's context compact. The following helper function filters the chat context down to user and assistant turns, then uses a separate LLM call to generate a brief summary string. It allows you to pass in any `LLM` instance (including a lighter or faster model) independently of the main voice agent.

**Python**:

In Python, [`LLMStream.collect()`](https://docs.livekit.io/agents/models/llm.md#collect) awaits the full response stream and returns a `CollectedResponse` with `text`, `tool_calls`, and `usage` fields.

```python
from livekit.agents import llm, ChatContext, function_tool, Agent, RunContext

async def summarize_session(summarizer: llm.LLM, chat_ctx: ChatContext) -> str | None:
    """Generate a brief summary of user/assistant turns using a separate LLM call."""
    summary_ctx = ChatContext()
    summary_ctx.add_message(
        role="system",
        content="Summarize the conversation between user and assistant. Keep the summary brief, touching on the main topics and outcomes.",
    )

    n_summarized = 0
    for item in chat_ctx.items:
        if item.type != "message":
            continue
        if item.role not in ("user", "assistant"):
            continue
        if item.extra.get("is_summary") is True:  # avoid summarizing previous summaries
            continue
        text = (item.text_content or "").strip()
        if text:
            summary_ctx.add_message(role="user", content=f"{item.role}: {text}")
            n_summarized += 1

    if n_summarized == 0:
        return None

    response = await summarizer.chat(chat_ctx=summary_ctx).collect()
    return response.text.strip() if response.text else None


class TriageAgent(Agent):
    # ...

    @function_tool()
    async def transfer_to_specialist(self, context: RunContext, topic: str):
        """Hand off to a specialist once triage is complete."""
        summarizer = self.session.llm  # or pass a different model, e.g. openai.LLM(model="gpt-4o-mini")
        summary = await summarize_session(summarizer, self.chat_ctx) if summarizer else None

        # Build a fresh context with only the summary for the next agent
        chat_ctx = ChatContext()
        if summary:
            chat_ctx.add_message(role="system", content=f"Prior conversation summary: {summary}")

        return SpecialistAgent(topic, chat_ctx=chat_ctx)

```

---

**Node.js**:

The following example uses `collect()` to accumulate the full response:

```ts
import { voice, llm } from '@livekit/agents';
import { LLM } from '@livekit/agents/llm';
import { z } from 'zod';

async function summarizeSession(
  summarizerLlm: llm.LLM,
  chatCtx: llm.ChatContext,
): Promise<string | null> {
  const summaryCtx = new llm.ChatContext();
  summaryCtx.addMessage({
    role: 'system',
    content: 'Summarize the conversation between user and assistant. Keep the summary brief, touching on the main topics and outcomes.',
  });

  let nSummarized = 0;
  for (const item of chatCtx.items) {
    if (item.type !== 'message') continue;
    if (item.role !== 'user' && item.role !== 'assistant') continue;
    if (item.extra?.is_summary === true) continue; // avoid summarizing previous summaries
    const text = item.textContent?.trim();
    if (text) {
      summaryCtx.addMessage({ role: 'user', content: `${item.role}: ${text}` });
      nSummarized++;
    }
  }

  if (nSummarized === 0) return null;

  const response = await summarizerLlm.chat({ chatCtx: summaryCtx }).collect();
  return response.text || null;
}

function createTriageAgent() {
  return voice.Agent.create({
    // ...
    tools: [
      llm.tool({
        name: 'transferToSpecialist',
        description: 'Hand off to a specialist once triage is complete.',
        parameters: z.object({ topic: z.string() }),
        execute: async ({ topic }, { ctx }) => {
          const sessionLlm = ctx.session.llm;
          const summary =
            sessionLlm instanceof LLM
              ? await summarizeSession(sessionLlm, ctx.session.currentAgent.chatCtx)
              : null;

          // Build a fresh context with only the summary for the next agent
          const chatCtx = new llm.ChatContext();
          if (summary) {
            chatCtx.addMessage({ role: 'system', content: `Prior conversation summary: ${summary}` });
          }

          return llm.handoff({
            agent: createSpecialistAgent(topic, chatCtx),
            returns: `Transferring to ${topic} specialist`,
          });
        },
      }),
    ],
  });
}

```

Other strategies for managing context at handoff:

- **Truncate:** Pass `chat_ctx.copy().truncate(max_items=6)` to carry only the last few turns.
- **Userdata summary:** Store key facts in `userdata` and inject a brief summary (for example, as YAML or JSON) as a system message when the next agent starts.

## Per-agent configuration

An `Agent` or `AgentTask` can override the defaults that its session sets. The agent's value applies while that agent is active, and the framework resolves the effective value at each handoff, so it reverts when a later agent doesn't set one.

### Model overrides

Set the corresponding attribute in your `Agent` or `AgentTask` constructor to give one agent its own STT, VAD, LLM, or TTS.

For instance, you can change the voice for a specific agent by overriding the `tts` attribute:

**Python**:

```python
from livekit.agents import Agent, inference

class CustomerServiceManager(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a customer service manager who can handle escalated issues.",
            tts=inference.TTS(model="fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a")
        )

```

---

**Node.js**:

```ts
import { voice, inference } from '@livekit/agents';

function createCustomerServiceManager() {
  return voice.Agent.create({
    instructions: 'You are a customer service manager who can handle escalated issues.',
    tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'fa4c9eb3dccc4806b382b40d61c6b10a' }),
  });
}

```

### Turn handling overrides

You can override turn handling per agent through the same constructor. Pass a `turn_handling` object to give one agent its own endpointing, turn detection, or interruption behavior. An agent that collects an account number, for example, can allow longer pauses than the agent that handed off to it:

**Python**:

```python
from livekit.agents import Agent

class AccountLookupAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You collect the caller's account number.",
            turn_handling={"endpointing": {"min_delay": 1.2}},
        )

```

---

**Node.js**:

```ts
import { voice } from '@livekit/agents';

function createAccountLookupAgent() {
  return voice.Agent.create({
    instructions: "You collect the caller's account number.",
    turnHandling: {
      turnDetection: undefined, // inherit the session's turn detection; null opts out
      endpointing: { minDelay: 1200 },
      interruption: {},
      preemptiveGeneration: {},
    },
  });
}

```

Python expresses endpointing delays in seconds and Node.js expresses them in milliseconds. To learn more, see [EndpointingOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#endpointingoptions-parameters).

> 🔥 **Node.js turn handling on an Agent**
> 
> `Agent` requires every `turnHandling` key except `userTurnLimit`, so pass `turnDetection: undefined` and empty objects for the keys you aren't setting. `AgentSession` accepts a partial object.

A runtime [`AgentSession.update_options()`](https://docs.livekit.io/reference/agents/turn-handling-options.md#update-endpointing-at-runtime) call still replaces endpointing and turn detection on the agent that's currently active, and the agent's own value returns at the next handoff.

The following keys resolve per agent:

| Key | Python | Node.js |
| --- | --- | --- |
| `endpointing` | Yes | Yes |
| `turn_detection` / `turnDetection` | Yes | Yes |
| `interruption.enabled` | Yes | Yes |
| `interruption.mode` | Yes | Yes |
| `interruption.discard_audio_if_uninterruptible` / `discardAudioIfUninterruptible` | No | Yes |
| `preemptive_generation` / `preemptiveGeneration` | Yes | No |
| `user_turn_limit` and the remaining `interruption` fields | No | No |

Turn handling is a constructor parameter, not a runtime one. The `Agent.update_options()` method doesn't accept it. The exception is `turn_detection`, which is a settable property on the agent in Python and applies to the agent that's currently active.

### Updating models at runtime

To replace a model on the active agent without a full handoff, call `update_options()` (`updateOptions()` in Node.js) on the `Agent`. The method takes an `stt`, `vad`, `llm`, or `tts` parameter, and an `expressive` setting. It changes only what you pass. The `stt`, `llm`, and `tts` parameters also accept an inference model string, the same as the constructor. To turn off a model, pass `None` in Python or `null` in Node.js. This overrides the session default.

If the agent is active, the STT and VAD change immediately. The LLM and TTS change at the next generation or synthesis. If the agent isn't active, the new model replaces the stored model. The agent then uses the new model at the next start. In Python, the call is synchronous. In Node.js, the call returns a promise. You must await it.

The `expressive` parameter turns [expressive mode](https://docs.livekit.io/agents/models/tts/expressive.md) on or off for this agent. It overrides the session setting, so you can change expressive mode for one agent without changing the others. The change applies at the next reply.

The following tool switches the active agent to a more capable LLM for complex requests:

**Python**:

```python
from livekit.agents import Agent, RunContext, function_tool

class Assistant(Agent):
    @function_tool()
    async def escalate_to_advanced_model(self, context: RunContext) -> str:
        """Switch to a more capable model for complex requests."""
        self.update_options(llm="openai/chat-latest")
        return "Switched to the advanced model."

```

---

**Node.js**:

```ts
import { voice, llm } from '@livekit/agents';

function createAssistant() {
  return voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
    tools: [
      llm.tool({
        name: 'escalateToAdvancedModel',
        description: 'Switch to a more capable model for complex requests.',
        execute: async (_, { ctx }) => {
          await ctx.session.currentAgent.updateOptions({ llm: 'openai/chat-latest' });
          return 'Switched to the advanced model.';
        },
      }),
    ],
  });
}

```

> 🔥 **Realtime models can't be replaced on an active agent**
> 
> While the agent is active, you can't set the `llm` parameter to a `RealtimeModel` or a `DuplexModel`. You also can't replace one of these models with a different model. Both calls raise an error. A realtime model opens a session with the model provider at agent start. That session can't move to a different model. To change it, use [`update_agent`](#active-agent) and hand off to a new agent. The method checks the models before it changes them. If a call fails, the agent stays the same.

#### Choosing a runtime update method

You can change models or options in three ways while a session runs. Each way applies at a different level. `Agent.update_options()` and a model's own `update_options()` have the same name, but they do different things. `Agent.update_options()` gives the agent a different model, for example a new TTS model. A model's own `update_options()` keeps the same model and changes its settings, for example the temperature of an LLM.

| Method | Scope | Use it to |
| --- | --- | --- |
| `Agent.update_options()` | Same agent, different model | Replace the STT, VAD, LLM, or TTS on the active agent, or change its expressive mode. |
| [`AgentSession.update_agent()`](#active-agent) | New agent instance | Hand off to a different agent, including its instructions and tools. |
| [`<model>.update_options()`](https://docs.livekit.io/reference/agents/inference-llm-parameters.md#updating-options-at-runtime) | Same model instance | Change provider options on a model, such as the temperature or model string on an `inference.LLM`. |

## Examples

These examples show how to build more complex workflows with multiple agents:

- **[Drive-thru agent](https://github.com/livekit/agents/tree/main/examples/drive_thru)**: A complex food ordering agent with tasks, tools, and a complete evaluation suite.

- **[Front-desk agent](https://github.com/livekit/agents/blob/main/examples/frontdesk)**: A calendar booking agent with tasks, tools, and evaluations.

- **[Restaurant Agent](https://docs.livekit.io/reference/recipes/restaurant-agent.md)**: A multi-agent restaurant system using handoffs and shared state between agents.

## Additional resources

For more information on concepts covered in this topic, see the following related topics:

- **[Workflows](https://docs.livekit.io/agents/logic/workflows.md)**: Complete guide to defining and using workflows in your agents.

- **[Tool definition and use](https://docs.livekit.io/agents/logic/tools.md)**: Complete guide to defining and using tools in your agents.

- **[Tasks & task groups](https://docs.livekit.io/agents/build/tasks.md)**: Complete guide to defining and using tasks and task groups in your agent workflows.

- **[Nodes](https://docs.livekit.io/agents/build/nodes.md)**: Add custom behavior to any component of the voice pipeline.

- **[Agent speech](https://docs.livekit.io/agents/build/audio.md)**: Customize the speech output of your agents.

- **[Test & Evaluate](https://docs.livekit.io/testing.md)**: Test every aspect of your agents with a custom test suite.

---

This document was rendered at 2026-12-24T14:31:35.239Z.
For the latest version of this document, see [https://docs.livekit.io/agents/logic/agents-handoffs.md](https://docs.livekit.io/agents/logic/agents-handoffs.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).