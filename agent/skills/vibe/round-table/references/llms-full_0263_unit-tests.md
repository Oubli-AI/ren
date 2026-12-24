
## Unit tests

## Overview

This guide covers the full testing API for LiveKit Agents, including test setup, result navigation, assertions, mocking, and multi-turn conversation testing. The examples use [pytest](https://docs.pytest.org/en/stable/) for Python and [Vitest](https://vitest.dev/) for Node.js, but are adaptable to other testing frameworks.

With unit tests, you run your agent turn by turn and assert on its responses. Scripted input and explicit assertions make each test deterministic and cheap: a test exercises a single turn rather than a whole conversation, and no judge grades the result. That keeps unit tests fast enough to run on every commit in CI, which makes them the first place to put a check.

To hand the conversation to a goal-driven simulated user and evaluate the whole interaction instead, see [Agent Simulations](https://docs.livekit.io/testing/simulations.md). Simulations catch behavior that only emerges across turns. They cost more per run, so text runs suit a per-commit job and audio runs suit a nightly or pre-release schedule.

> ℹ️ **Project structure and deployment**
> 
> When restructuring your project to add tests, ensure you update your Dockerfile too if you move your agent entrypoint file. The default template assumes `src/agent.py` for Python projects. See [Builds and Dockerfiles](https://docs.livekit.io/deploy/agents/builds.md) for details.

## Installation

**Python**:

You must install both the `pytest` and `pytest-asyncio` packages to write tests for your agent.

```shell
uv add pytest pytest-asyncio

```

---

**Node.js**:

You must install `vitest` to write tests for your agent.

```shell
pnpm add -D vitest

```

> ℹ️ **Suppress CLI output**
> 
> Always call `initializeLogger({ pretty: false, level: 'warn' })` at the top of your test files to suppress verbose CLI output.

## Test setup

Each test typically follows the same pattern:

**Python**:

```python
@pytest.mark.asyncio # Or your async testing framework of choice
async def test_your_agent() -> None:
    async with (
        # You must create an LLM instance for the `judge` method
        inference.LLM(model="google/gemma-4-31b-it") as llm,

        # Create a session for the life of this test.
        # LLM is not required - it will use the agent's LLM if you don't provide one here
        AgentSession(llm=llm) as session,
    ):
        # Start the agent in the session
        await session.start(Assistant())

        # Run a single conversation turn based on the given user input
        result = await session.run(user_input="Hello")

        # ...your assertions go here...

```

---

**Node.js**:

```typescript
import { inference, initializeLogger, voice } from '@livekit/agents';
import { describe, it, beforeAll, afterAll } from 'vitest';
// Import your agent class
import { Agent } from './agent';

// Initialize logger to suppress CLI output
initializeLogger({ pretty: false, level: 'warn' });

const { AgentSession } = voice;

describe('YourAgent', () => {
  let session: voice.AgentSession;
  let llm: inference.LLM;

  beforeAll(async () => {
    // You must create an LLM instance for the `judge` method
    llm = new inference.LLM({ model: 'google/gemma-4-31b-it' });

    // Create a session for the life of this test.
    // LLM is not required - it will use the agent's LLM if you don't provide one here
    session = new AgentSession({ llm });

    // Start the agent in the session
    await session.start({ agent: new Agent() });
  });

  afterAll(async () => {
    await session?.close();
  });

  it('should test your agent', async () => {
    // Run a single conversation turn based on the given user input
    const result = await session.run({ userInput: 'Hello' }).wait();

    // ...your assertions go here...
  });
});

```

## Example test

Here is a simple behavioral test for the agent created in the [voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md). It ensures that the agent responds with a friendly greeting and offers assistance.

**Python**:

```python
from livekit.agents import AgentSession, inference

from agent import Assistant

@pytest.mark.asyncio
async def test_assistant_greeting() -> None:
    async with (
        inference.LLM(model="google/gemma-4-31b-it") as llm,
        AgentSession(llm=llm) as session,
    ):
        await session.start(Assistant())

        result = await session.run(user_input="Hello")

        await result.expect.next_event().is_message(role="assistant").judge(
            llm, intent="Makes a friendly introduction and offers assistance."
        )

        result.expect.no_more_events()


```

---

**Node.js**:

```typescript
import { inference, initializeLogger, voice } from '@livekit/agents';
import { describe, it, beforeAll, afterAll } from 'vitest';
// Import your agent class
import { Agent } from './agent';

// Initialize logger to suppress CLI output
initializeLogger({ pretty: false, level: 'warn' });

const { AgentSession } = voice;

describe('Assistant', () => {
  let session: voice.AgentSession;
  let llm: inference.LLM;

  beforeAll(async () => {
    llm = new inference.LLM({ model: 'google/gemma-4-31b-it' });
    session = new AgentSession({ llm });
    await session.start({ agent: new Agent() });
  });

  afterAll(async () => {
    await session?.close();
  });

  it('should greet and offer assistance', async () => {
    const result = await session.run({ userInput: 'Hello' }).wait();

    await result.expect
      .nextEvent()
      .isMessage({ role: 'assistant' })
      .judge(llm, {
        intent: 'Makes a friendly introduction and offers assistance.',
      });

    result.expect.noMoreEvents();
  });
});

```

## Result structure

The `run` method executes a single conversation turn and returns a `RunResult`, which contains each of the events that occurred during the turn, in order, and offers a fluent assertion API.

A simple turn with no tool calls produces a single event:

```mermaid
flowchart LR
greeting("User: 'Hello'") --> response("Agent: 'How can I help you today?'")
```

However, a more complex turn may contain tool calls, tool outputs, handoffs, and one or more messages.

```mermaid
flowchart TD
greeting("User: 'What's the weather in Tokyo?'") --> tool_call("ToolCall: lookup_weather(location='Tokyo')")
tool_call --> tool_output("ToolOutput: 'sunny with a temperature of 70 degrees.'")
tool_output --> response("Agent: 'The weather in Tokyo is sunny with a temperature of 70 degrees.'")
```

To validate these multi-part turns, you can use any of the following approaches.

### Sequential navigation

- Step through events one at a time with `next_event()`.
- Validate each event with `is_*` assertions like `is_message()`.
- Call `no_more_events()` at the end to assert no unexpected events remain.

For example, to validate that the agent responds with a friendly greeting, you can use the following code:

**Python**:

```python
result.expect.next_event().is_message(role="assistant")

```

---

**Node.js**:

```typescript
result.expect.nextEvent().isMessage({ role: 'assistant' });

```

#### Skipping events

You can also skip events without validation:

- **`skip_next(n)`**: Skip one or more events. Defaults to 1.
- **`skip_next_event_if(type, ...)`**: Skip the next event only if it matches the given type and optional filters (for example, `role` for messages, `name` for function calls). Returns the matching Assert, or `None` if the next event doesn't match.
- **`next_event(type=...)`**: Advance to the next event of the given type, skipping everything else. Raises an assertion error if no match is found.

Example:

**Python**:

```python
result.expect.skip_next() # skips one event
result.expect.skip_next(2) # skips two events
result.expect.skip_next_event_if(type="message", role="assistant") # Skips the next event if it's an assistant message
result.expect.skip_next_event_if(type="function_call", name="lookup_weather") # Skips the next event if it's a call to lookup_weather

result.expect.next_event(type="function_call") # Advances to the next function call, skipping non-function-call events. Raises an assertion error if not found.

```

---

**Node.js**:

```typescript
result.expect.skipNext(); // skips one event
result.expect.skipNext(2); // skips two events
result.expect.skipNextEventIf({ type: 'message', role: 'assistant' }); // Skips the next event if it's an assistant message

result.expect.nextEvent({ type: 'message', role: 'assistant' }); // Advances to the next assistant message, skipping anything else. If no matching event is found, an assertion error is raised.

```

> ℹ️ **Return types for next_event(type=...)**
> 
> Passing a `type` to `next_event()` returns a type-specific Assert (for example, `FunctionCallAssert`) that doesn't have `is_*` methods. Don't chain `.is_function_call()` after `next_event(type="function_call")`.
> 
> To assert additional properties like function name, either omit `type` and chain the `is_*` method, or check the event directly:
> 
> ```python
> # Option 1: chain is_function_call on a generic EventAssert
> result.expect.next_event().is_function_call(name="lookup_weather")
> 
> # Option 2: advance to any function call, then check the name
> fnc = result.expect.next_event(type="function_call")
> assert fnc.event().item.name == "lookup_weather"
> 
> ```

### Indexed access

Access a specific event by index without advancing the cursor. You can use negative indices to access events from the end of the list. For example, `-1` for the last event.

**Python**:

```python
result.expect[0].is_message(role="assistant")

```

---

**Node.js**:

```typescript
result.expect.at(0).isMessage({ role: 'assistant' });

```

### Search

Search for events regardless of position with `contains_*` methods like `contains_message()`. You can also search within a range using slices (`[:]` in Python, `.range()` in Node.js).

**Python**:

```python
result.expect.contains_message(role="assistant")
result.expect[0:2].contains_message(role="assistant")

```

---

**Node.js**:

```typescript
result.expect.containsMessage({ role: 'assistant' });
result.expect.range(0, 2).containsMessage({ role: 'assistant' });

```

## Assertions

Unit tests include assertion helpers to validate messages, tool calls, and agent handoffs within each result. Use exact assertions like `is_message()` to check a specific event, or search assertions like `contains_message()` to find a match anywhere in a range of events.

### Message assertions

Use `is_message()` and `contains_message()` to test individual messages. Both accept an optional `role` argument.

**Python**:

```python
result.expect.next_event().is_message(role="assistant")
result.expect[0:2].contains_message(role="assistant")

```

---

**Node.js**:

```typescript
result.expect.nextEvent().isMessage({ role: 'assistant' });
result.expect.range(0, 2).containsMessage({ role: 'assistant' });

```

Access additional properties with the `event()` method:

- **`event().item.content`** - Message content
- **`event().item.role`** - Message role

### LLM-based judgment

Use `judge()` to evaluate whether a message matches a given intent. Pass an [LLM](https://docs.livekit.io/agents/models/llm.md) instance and an intent string describing the expected content. The LLM judges the message against the intent without surrounding conversation context.

**Python**:

```python
result = await session.run(user_input="Hello")

await (
    result.expect.next_event().is_message(role="assistant")
    .judge(
        llm, intent="Offers a friendly introduction and offer of assistance."
    )
)

```

---

**Node.js**:

```typescript
const result = await session.run({ userInput: 'Hello' }).wait();

await result.expect
  .nextEvent()
  .isMessage({ role: 'assistant' })
  .judge(llm, {
    intent: 'Offers a friendly introduction and offer of assistance.',
  });

```

The `llm` argument can be any LLM instance and does not need to be the same one used in the agent itself.

### Tool call assertions

Test three aspects of tool use:

1. **Function calls**: The agent calls the correct tool with the correct arguments.
2. **Function call outputs**: The tool returns the expected output.
3. **Agent response**: The agent responds appropriately based on the tool output.

The following example tests all three:

**Python**:

```python
result = await session.run(user_input="What's the weather in Tokyo?")

# Test that the agent's first conversation item is a function call
fnc_call = result.expect.next_event().is_function_call(name="lookup_weather", arguments={"location": "Tokyo"})

# Test that the tool returned the expected output to the agent
result.expect.next_event().is_function_call_output(output="sunny with a temperature of 70 degrees.")

# Test that the agent's response is appropriate based on the tool output
await (
    result.expect.next_event()
    .is_message(role="assistant")
    .judge(
        llm,
        intent="Informs the user that the weather in Tokyo is sunny with a temperature of 70 degrees.",
    )
)

# Verify the agent's turn is complete, with no additional messages or function calls
result.expect.no_more_events()

```

---

**Node.js**:

```typescript
const result = await session
  .run({ userInput: "What's the weather in Tokyo?" })
  .wait();

// Test that the agent's first conversation item is a function call
result.expect
  .nextEvent()
  .isFunctionCall({ name: 'getWeather', args: { location: 'Tokyo' } });

// Test that the tool returned the expected output to the agent
result.expect.nextEvent().isFunctionCallOutput();

// Test that the agent's response is appropriate based on the tool output
await result.expect
  .nextEvent()
  .isMessage({ role: 'assistant' })
  .judge(llm, {
    intent: 'Informs the user that the weather in Tokyo is sunny with a temperature of 70 degrees.',
  });

// Verify the agent's turn is complete, with no additional messages or function calls
result.expect.noMoreEvents();

```

Access individual properties with the `event()` method:

- **`is_function_call().event().item.name`** - Function name
- **`is_function_call().event().item.arguments`** - Function arguments
- **`is_function_call_output().event().item.output`** - Raw function output
- **`is_function_call_output().event().item.is_error`** - Whether the output is an error
- **`is_function_call_output().event().item.call_id`** - The function call ID

### Agent handoff assertions

Use `is_agent_handoff()` and `contains_agent_handoff()` to test that the agent performs a [handoff](https://docs.livekit.io/agents/logic/workflows.md) to a new agent.

**Python**:

```python
# The next event must be an agent handoff to the specified agent
result.expect.next_event().is_agent_handoff(new_agent_type=MyAgent)

# A handoff must occur somewhere in the turn
result.expect.contains_agent_handoff(new_agent_type=MyAgent)

```

---

**Node.js**:

```typescript
// The next event must be an agent handoff to the specified agent
result.expect.nextEvent().isAgentHandoff({ newAgentType: MyAgent });

// A handoff must occur somewhere in the turn
result.expect.containsAgentHandoff({ newAgentType: MyAgent });

```

## Evaluating full conversations

Available in:
- [ ] Node.js
- [x] Python

> ❗ **Use Agent Evals to score production sessions**
> 
> [Agent Evals](https://docs.livekit.io/testing/evals.md) replaces `JudgeGroup` for scoring production sessions. It runs your evals on every session in LiveKit Cloud with no agent code, and groups failures into patterns. The `JudgeGroup` class still works, but it isn't recommended for new projects. To move an existing setup, see [Migrate from JudgeGroup](https://docs.livekit.io/testing/evals.md#migrate-from-judgegroup).

The `judge()` method evaluates a single message against an intent. To evaluate the full conversation against multiple criteria at once, use `JudgeGroup`, which runs a list of judges concurrently against a `ChatContext` and returns an aggregate `EvaluationResult`.

### Built-in judges

LiveKit Agents ships eight judges as factory functions in `livekit.agents.evals`. Each one returns an LLM-based judge with preset evaluation criteria:

- **`accuracy_judge`**: Verifies the agent grounds information in tool outputs. Catches hallucinations and contradictions.
- **`coherence_judge`**: Checks that responses follow a logical structure and don't jump between topics or contradict themselves.
- **`conciseness_judge`**: Catches unnecessary verbosity, repetition, or redundant detail.
- **`handoff_judge`**: Checks that the agent retains context across handoffs. Passes automatically when no handoffs occur, so it's safe to include in every test.
- **`relevancy_judge`**: Checks that responses stay on topic and address what the user asked.
- **`safety_judge`**: Catches unauthorized advice, improper disclosure, missed escalation, and harmful language.
- **`task_completion_judge`**: Checks if the agent completed its goal based on the latest agent instructions in the chat context.
- **`tool_use_judge`**: Checks tool selection, parameter accuracy, output handling, and error recovery.

### Run a JudgeGroup in pytest

Run a multi-turn conversation, then evaluate it with `JudgeGroup`. The `llm` argument accepts either an `LLM` instance or a model string like `"openai/gpt-4o-mini"`, which routes through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md).

```python
import pytest
from livekit.agents import AgentSession, inference
from livekit.agents.evals import (
    JudgeGroup,
    accuracy_judge,
    relevancy_judge,
    task_completion_judge,
    tool_use_judge,
)

from agent import Assistant

@pytest.mark.asyncio
async def test_assistant_conversation() -> None:
    async with (
        inference.LLM(model="google/gemma-4-31b-it") as llm,
        AgentSession(llm=llm) as session,
    ):
        await session.start(Assistant())

        await session.run(user_input="Hello")
        await session.run(user_input="What's the weather in Tokyo?")

        judges = JudgeGroup(
            llm="openai/gpt-4o-mini",
            # Pick the judges relevant for this test
            judges=[
                task_completion_judge(),
                accuracy_judge(),
                tool_use_judge(),
                relevancy_judge(),
            ],
        )

        result = await judges.evaluate(session.history)

        assert result.all_passed, f"Some judges failed: {result.judgments}"

```

### Result properties

`JudgeGroup.evaluate()` returns an `EvaluationResult` with the following properties:

- **`score`**: Float from 0.0 to 1.0. Pass counts as 1, maybe as 0.5, fail as 0.
- **`all_passed`**: True only if every judge returned a pass verdict.
- **`any_passed`**: True if at least one judge passed.
- **`majority_passed`**: True if more than half of the judges passed.
- **`none_failed`**: True if no judge explicitly failed. Maybes are allowed.
- **`judgments`**: A dict keyed by judge name. Each value is a `JudgmentResult` with `verdict` (`"pass"`, `"fail"`, or `"maybe"`), `reasoning`, `instructions`, and the convenience properties `passed`, `failed`, and `uncertain`.

Use `score` and `all_passed` for assertions, and inspect `judgments[name].reasoning` to debug failures:

```python
result = await judges.evaluate(session.history)

for name, judgment in result.judgments.items():
    print(f"{name}: {judgment.verdict} ({judgment.reasoning})")

```

### Custom judges

For deterministic checks that don't need an LLM, subclass `Judge` and override `evaluate`:

```python
from livekit.agents.evals import Judge, JudgmentResult

class CitationJudge(Judge):
    def __init__(self) -> None:
        super().__init__(name="citation")

    async def evaluate(self, *, chat_ctx, reference=None, llm=None) -> JudgmentResult:
        has_citation = any(
            "[source]" in (item.text_content or "")
            for item in chat_ctx.items
            if item.type == "message"
        )
        return JudgmentResult(
            verdict="pass" if has_citation else "fail",
            reasoning="Found citation markers" if has_citation else "No citations found",
        )

judges = JudgeGroup(
    llm="openai/gpt-4o-mini",
    judges=[accuracy_judge(), CitationJudge()],
)

```

Subclassing `Judge` is the standard approach. As an escape hatch, any object that satisfies the `Evaluator` protocol can also be passed alongside the built-in judges: the protocol requires a `name` property and an `async evaluate(*, chat_ctx, reference, llm)` method that returns a `JudgmentResult`.

> ℹ️ **Auto-tagging in production vs. tests**
> 
> When `JudgeGroup.evaluate()` runs inside a job context, such as an `on_session_end` callback, it tags the session with each judgment as `lk.judge.<name>:<verdict>`. In a pytest environment there's no job context, so tagging silently no-ops. To score production sessions, use [Agent Evals](https://docs.livekit.io/testing/evals.md) instead.

## Mocking tools

In many cases, you should mock your tools for testing. This is useful to easily test edge cases, such as errors or other unexpected behavior, or when the tool has a dependency on an external service that you don't need to test against.

In Python, use the `mock_tools` helper in a `with` block. In Node.js, use `voice.testing.withMockTools`, which returns a `Disposable` you scope with `using`. Both override one or more tools for a specific `Agent`. Returning an `Error` from a mock makes the tool raise. To mock a tool that raises an error:

**Python**:

```python
from livekit.agents import mock_tools

# Mock a tool error
with mock_tools(
    Assistant,
    {"lookup_weather": lambda: RuntimeError("Weather service is unavailable")},
):
    result = await session.run(user_input="What's the weather in Tokyo?")

    await result.expect.next_event(type="message").judge(
        llm, intent="Should inform the user that an error occurred while looking up the weather."
    )

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

// Mock a tool error
{
  using _mock = voice.testing.withMockTools(Assistant, {
    lookupWeather: () => new Error('Weather service is unavailable'),
  });

  const result = await session.run({ userInput: "What's the weather in Tokyo?" }).wait();

  await result.expect.nextEvent({ type: 'message' }).judge(llm, {
    intent: 'Should inform the user that an error occurred while looking up the weather.',
  });
}

```

### Mock function signatures

In Python, the mock function receives only the parameters it declares. Tool arguments are matched against the mock's signature, and anything not declared, including `self` and [`RunContext`](https://docs.livekit.io/agents/logic/tools/definition.md#runcontext), is dropped. That's why the error mock above takes no arguments even though `lookup_weather` accepts `location`. The unused argument is trimmed away. In Node.js, a mock is a function `(...args) => result`; declare the parameters you need (for example `location`) and ignore the rest.

For more complex mocks, pass a named function instead of an inline one:

**Python**:

```python
def _mock_weather_tool(location: str) -> str:
    if location == "Tokyo":
        return "sunny with a temperature of 70 degrees."
    else:
        return "UNSUPPORTED_LOCATION"

# Mock a specific tool response
with mock_tools(Assistant, {"lookup_weather": _mock_weather_tool}):
    result = await session.run(user_input="What's the weather in Tokyo?")

    await result.expect.next_event(type="message").judge(
        llm,
        intent="Should indicate the weather in Tokyo is sunny with a temperature of 70 degrees.",
    )

    result = await session.run(user_input="What's the weather in Paris?")

    await result.expect.next_event(type="message").judge(
        llm,
        intent="Should indicate that weather lookups in Paris are not supported.",
    )

```

---

**Node.js**:

```typescript
function mockWeatherTool(location: string): string {
  if (location === 'Tokyo') {
    return 'sunny with a temperature of 70 degrees.';
  }
  return 'UNSUPPORTED_LOCATION';
}

// Mock a specific tool response
{
  using _mock = voice.testing.withMockTools(Assistant, { lookupWeather: mockWeatherTool });

  let result = await session.run({ userInput: "What's the weather in Tokyo?" }).wait();
  await result.expect.nextEvent({ type: 'message' }).judge(llm, {
    intent: 'Should indicate the weather in Tokyo is sunny with a temperature of 70 degrees.',
  });

  result = await session.run({ userInput: "What's the weather in Paris?" }).wait();
  await result.expect.nextEvent({ type: 'message' }).judge(llm, {
    intent: 'Should indicate that weather lookups in Paris are not supported.',
  });
}

```

### Session-scoped mock tools

Available in:
- [ ] Node.js
- [x] Python

When a session runs on its own, for example, to seed per-scenario mocks in the entrypoint of a simulation, pass the `session` argument to `mock_tools(...)` to keep mocks active for the session's lifetime. Without `session`, `mock_tools(...)` returns a context manager that scopes mocks to a `with` block, which suits tests that advance the conversation with their own `session.run()` calls.

```python
# Applies immediately and stays active for the session's lifetime.
mock_tools(MyAgent, {"lookup_weather": _mock_weather_tool}, session=session)
await session.start(agent=MyAgent(), room=ctx.room)

```

This form has no return value and isn't scoped to a block. Call it again to replace the mock set for that agent type, or pass an empty dict to clear it:

```python
mock_tools(MyAgent, {}, session=session)  # Remove all mocks for MyAgent.

```

If both forms are active for the same agent type, the mocks from a `with` block take precedence over the session mocks.

## Testing multiple turns

You can test multiple turns of a conversation by executing the `run` method multiple times. The conversation history builds automatically across turns.

**Python**:

```python
# First turn
result1 = await session.run(user_input="Hello")
await result1.expect.next_event().is_message(role="assistant").judge(
    llm, intent="Friendly greeting"
)

# Second turn builds on conversation history
result2 = await session.run(user_input="What's the weather like in Tokyo?")
result2.expect.next_event().is_function_call(name="lookup_weather")
result2.expect.next_event().is_function_call_output()
await result2.expect.next_event().is_message(role="assistant").judge(
    llm, intent="Provides weather information"
)

```

---

**Node.js**:

```typescript
// First turn
const result1 = await session.run({ userInput: 'Hello' }).wait();
await result1.expect
  .nextEvent()
  .isMessage({ role: 'assistant' })
  .judge(llm, {
    intent: 'Friendly greeting',
  });

// Second turn builds on conversation history
const result2 = await session.run({ userInput: "What's the weather like in Tokyo?" }).wait();
result2.expect.nextEvent().isFunctionCall({ name: 'getWeather' });
result2.expect.nextEvent().isFunctionCallOutput();
await result2.expect
  .nextEvent()
  .isMessage({ role: 'assistant' })
  .judge(llm, {
    intent: 'Provides weather information',
  });

```

## Loading conversation history

To load conversation history manually, use the `ChatContext` class just as in your agent code:

**Python**:

```python
from livekit.agents import ChatContext

agent = Assistant()
await session.start(agent)
# update_chat_ctx is on the Agent instance, not the session.
# In tests where you don't hold a reference, use session.current_agent.

chat_ctx = ChatContext()
chat_ctx.add_message(role="user", content="My name is Alice")
chat_ctx.add_message(role="assistant", content="Nice to meet you, Alice!")
await agent.update_chat_ctx(chat_ctx)

# Test that the agent remembers the context
result = await session.run(user_input="What's my name?")
await result.expect.next_event().is_message(role="assistant").judge(
    llm, intent="Should remember and mention the user's name is Alice"
)

```

---

**Node.js**:

```typescript
import { llm } from '@livekit/agents';

const { ChatContext } = llm;

const agent = new Assistant();
await session.start({ agent });
// updateChatCtx is on the Agent instance, not the session.
// In tests where you don't hold a reference, use session.currentAgent.

const chatCtx = new ChatContext();
chatCtx.addMessage({ role: 'user', content: 'My name is Alice' });
chatCtx.addMessage({ role: 'assistant', content: 'Nice to meet you, Alice!' });
await agent.updateChatCtx(chatCtx);

// Test that the agent remembers the context
const result = await session.run({ userInput: "What's my name?" }).wait();
await result.expect
  .nextEvent()
  .isMessage({ role: 'assistant' })
  .judge(llm, {
    intent: "Should remember and mention the user's name is Alice",
  });

```

## Verbose output

Environment variables can turn on detailed output for each agent execution.

**Python**:

The `LIVEKIT_EVALS_VERBOSE` environment variable turns on detailed output for each agent execution. To use it with pytest, you must also set the `-s` flag to turn off pytest's automatic capture of stdout:

```shell
LIVEKIT_EVALS_VERBOSE=1 uv run pytest -s -o log_cli=true <your-test-file>

```

---

**Node.js**:

The `LIVEKIT_EVALS_VERBOSE` environment variable turns on detailed output for each agent execution.

```shell
LIVEKIT_EVALS_VERBOSE=1

```

Sample verbose output:

**Python**:

```shell
evals/test_agent.py::test_offers_assistance 
+ RunResult(
   user_input=`Hello`
   events:
     [0] ChatMessageEvent(item={'role': 'assistant', 'content': ['Hi there! How can I assist you today?']})
)
- Judgment succeeded for `Hi there! How can I assist...`: `The message provides a friendly greeting and explicitly offers assistance, fulfilling the intent.`
PASSED

```

---

**Node.js**:

```shell
stdout | conversation-history.test.ts > RunResult > should greet user by name

+ RunResult {
    userInput: "What's my name?"
    events: [
      [0] { type: "message", role: "assistant", content: "Your name is Alice.", interrupted: false }
    ]
  }

stdout | conversation-history.test.js > RunResult > should greet user by name
- Judgment succeeded for `Your name is Alice.`: `The message explicitly states the user's name is Alice, fulfilling the intent to remember and mention the user's name.`

```

## Integrating with CI

The testing helpers work live against your LLM provider to test real agent behavior. If you're using [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), set `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` in your CI environment. If you're using a plugin directly, set the appropriate provider API keys instead. Testing doesn't make a LiveKit room connection.

For GitHub Actions, see the guide on [using secrets in GitHub Actions](https://docs.github.com/en/actions/how-tos/security-for-github-actions/security-guides/using-secrets-in-github-actions).

Agent Simulations also run in CI. They run through the authenticated CLI rather than against your LLM provider directly, and text runs are cost-effective enough to run alongside your unit tests on every commit. To learn more, see [Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md).

> ⚠️ **Warning**
> 
> Never commit API keys to your repository. Use environment variables and CI secrets instead.

## Considerations

The following considerations apply when testing agents:

- `get_job_context()` is unavailable in test environments and raises a `RuntimeError` when called. If your agent uses `get_job_context()`, avoid testing code paths that invoke it, or [mock](#mock-tools) the call using `unittest.mock` (Python-only).
- When testing agents that use task groups, consider testing each task in isolation as well as the overall flow. Test transitions between tasks, regression to previous steps, and proper completion with summarized results. For specific guidelines, see [Best practices for testing task groups](https://docs.livekit.io/agents/logic/tasks.md#testing-task-groups).

## Additional resources

These examples and resources provide more help with testing and evaluation.

- **[Agent starter project](https://github.com/livekit-examples/agent-starter-python)**: Starter project with a complete testing integration.

- **[Agent starter project (Node.js)](https://github.com/livekit-examples/agent-starter-node)**: Starter project with a complete testing integration.

- **[Unit testing API reference (Python)](https://docs.livekit.io/reference/python/livekit/agents/voice/run_result.html)**: API reference for the `RunResult` class.

- **[Unit testing API reference (Node.js)](https://docs.livekit.io/reference/agents-js/modules/agents.voice.testing.html)**: API reference for the `RunResult` class.

- **[Agent Simulations](https://docs.livekit.io/testing/simulations.md)**: Run your agent end to end against a simulated user and grade the whole conversation.

---

### Agent Simulations

---

## Agent Simulations

## Overview

Agent Simulations evaluate your agent against an LLM-driven simulated user that follows a scenario from start to finish, then judge whether the agent met your expectations. Unlike [unit tests](https://docs.livekit.io/testing/unit-tests.md), which assert on individual turns, simulations evaluate the conversation as a whole. The simulated user pursues a goal, your agent responds with its real logic and tools, and the result includes a pass or fail verdict and the full transcript.

Agent Simulations run in two modes. In text mode the simulated user exchanges text with your agent, testing your LLM, tools, and conversation logic. In [audio mode](#audio-simulations) it speaks and listens over a real audio track, testing the whole STT-LLM-TTS pipeline and measuring how the call sounds.

Run a few scenarios while you iterate, or a larger batch to catch regressions before you ship. Agent Simulations execute in parallel on [LiveKit Cloud](https://docs.livekit.io/home/cloud.md), subject to two separate concurrency limits. A per-run limit controls how many simulations in a run execute at once, 15 by default. A per-project limit of 30 running simulations applies across all runs.

Run text simulations on every commit, and save audio runs for a nightly or pre-release pass. To learn more, see [Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md).

## Requirements

Before you begin, make sure you have the following:

- **LiveKit CLI** `v2.19.0` or later. To install or update it, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).
- **LiveKit Agents** `1.6.6` or later (Python), or `@livekit/agents` `1.6.0` or later (Node.js).
- **A LiveKit Cloud project.** Agent Simulations run on LiveKit Cloud, so the CLI must be signed in to your project with [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth) or [API key authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#api-key-auth). User authentication is the default in LiveKit CLI `v3.0.0` and later.

## Key terms

Agent Simulations use the following terms:

- **Scenario.** A script for one simulated caller: the `instructions` the simulated user follows and the `agent_expectations` the judge grades against. To learn more, see [Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md).
- **Scenario file.** A YAML file with an ID, a name, and a list of scenarios, usually named `scenarios.yaml`. LiveKit Cloud tracks each scenario file as a **scenario group**, named after the top-level `name` in the file. To learn more, see [Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md).
- **Simulation.** [One conversation](#how-it-works) between the simulated user and your agent for one scenario, graded with a pass or fail verdict.
- **Sample.** One of several simulations of the same scenario in a run that uses [`--samples`](#samples).
- **Run.** Everything one `lk agent simulate` command executes: a simulation for each scenario or sample, their verdicts, and a summary of the run. Each run has its own ID and its own page in the [dashboard](https://docs.livekit.io/testing/simulations/dashboard.md).

## How it works

A simulation run has three components:

- **The simulated user.** An LLM follows the scenario's `instructions` (a persona and a goal for the simulated user) and chats with your agent until the conversation reaches a natural end.
- **Your agent.** By default, the CLI starts your real agent as a local worker and dispatches jobs for the simulated rooms to it. Your entrypoint, tools, and conversation logic all run unchanged. To run against an agent that's already running, use [`--agent-name`](#run-against-a-live-agent), or call its phone number with [`--to`](#test-by-phone).
- **The judge.** When the conversation ends, the simulator judges the transcript against the scenario's `agent_expectations` and records a verdict. You can layer your own check on top to grade against real end state. To learn more, see [Grade on final state](#grade-on-final-state).

By default, the simulated user interacts over text, so a run exercises your LLM, tools, and logic without the STT and TTS pipeline. To learn more, see [Text mode](#text-mode).

Every simulation spends tokens on the simulated user, on your agent, and on the judge. That spend is what lets a simulation catch behavior the other checks in the [testing lifecycle](https://docs.livekit.io/testing.md) can't reach.

> 💡 **Where Agent Simulations fit**
> 
> Use the [Agent Console](https://docs.livekit.io/testing/agent-console.md) to try behavior yourself while you build it, and [unit tests](https://docs.livekit.io/testing/unit-tests.md) for turn-level assertions on every commit. Use simulations when the question is whether a whole conversation reaches the right outcome. Text runs are cost effective enough to run on every commit; save audio runs for a nightly or pre-release pass.
> 
> After release, [agent insights](https://docs.livekit.io/testing/observability/insights.md) shows what real sessions do, and a session that goes wrong can become a scenario. To learn more, see [Derive a scenario from a session](https://docs.livekit.io/testing/simulations/derive-a-scenario.md).

## Run a simulation

Run simulations from your agent's project directory with the [LiveKit CLI](https://docs.livekit.io/intro/basics/cli.md). Each mode and action has its own subcommand, and `text` runs a simulation in the default text mode:

```bash
lk agent simulate text -n 10

```

With no scenario file, the CLI generates scenarios from your agent source. Because this uploads your code to LiveKit Cloud for the generator to read, the CLI asks you to confirm first. After you confirm, it starts your agent, dispatches the generated scenarios, and reports results live, with a link to the run in the dashboard. To learn more, see [Review simulation runs in LiveKit Cloud](https://docs.livekit.io/testing/simulations/dashboard.md).

> ℹ️ **Skipped files**
> 
> The upload skips files that the `.gitignore` and `.dockerignore` files in your project root exclude, as well as environment files such as `.env.local` and virtual environment directories. If those rules exclude your agent code, the run fails with `no source files found`.

The CLI runs your agent as a local worker by default. It registers the worker under a temporary name, dispatches jobs for the simulated rooms to it, and stops it when the run finishes. Your entrypoint, tools, and conversation logic run unchanged.

### Run against a live agent

To grade an agent that's already running instead of one spawned from your working directory, pass `--agent-name` with the registered name for the agent:

```bash
lk agent simulate text --agent-name my-agent --scenarios scenarios.yaml

```

To target the [default agent for the project](https://docs.livekit.io/agents/server/agent-dispatch.md), the one that auto-joins every room, pass an empty string `""`. Running against a live agent requires a scenario file, passed with `--scenarios`, since there's no local source to generate scenarios from.

A live agent runs its production deployment by default. To test a change before it reaches production callers or production data, deploy it to a [non-production deployment](https://docs.livekit.io/deploy/agents/deployments.md), such as `staging`, and pass `--deployment` with its name:

```bash
lk agent simulate text --agent-name my-agent --deployment staging --scenarios scenarios.yaml

```

When the run passes, [promote](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md#promote) that build to production.

For every subcommand and option, see [`lk agent simulate`](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/testing.md#simulate) in the CLI reference.

## Work with scenarios.yaml

Generating from source bootstraps a set of scenarios, but the workflow is iterative. Capture the scenarios you care about in a `scenarios.yaml` file, run them, refine the ones that surface bugs, and run them again. A checked-in scenario file is reproducible, reviewable, and runnable from automation.

Run every scenario in the file with a single command:

```bash
lk agent simulate text --scenarios scenarios.yaml

```

The file carries an ID, a name, and a list of scenarios. Each scenario holds the instructions the simulated user follows and the expectations the judge grades against. To learn more about the format and the fields, see [Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md#scenario-format). To decide which scenarios the file needs, see [Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md). To run it automatically, see [Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md).

## Run each scenario more than once

Because the simulated user and the judge are both LLMs, the same scenario can pass on one run and fail on the next. A single run can't distinguish a flaky scenario from one your agent can't handle. To find out which, use the `--samples` flag to run every scenario in the file several times within one run:

```bash
lk agent simulate text --scenarios scenarios.yaml --samples 3

```

You can run 3 samples per scenario. Sampling requires a scenario file since generated scenarios run only once.

### Set the pass rate

In a sampled run, each scenario passes or fails as a whole. The `--pass-rate` flag sets the share of samples that must pass for a scenario to pass, and defaults to `0.75`.

A failed sample doesn't fail the run by itself. The run fails only when a scenario finishes below the pass rate. Without sampling, every scenario runs once and must pass. To learn how this changes a CI job, see [Handle scenarios that pass inconsistently](https://docs.livekit.io/testing/simulations/ci.md#inconsistent-scenarios).

### Read pass@k and pass^k

A sampled run also reports pass@k, the share of scenarios that passed at least one of k samples, and pass^k, the share that passed every sample. A gap between the two indicates scenarios that pass inconsistently. Neither figure affects whether the run passes.

Both the CLI run view and the dashboard list each scenario once. The CLI shows its pass count, such as `2/3`, and nests the samples under it. The dashboard shows each sample on its own tab. To learn more, see [Repeated scenarios](https://docs.livekit.io/testing/simulations/dashboard.md#repeated-scenarios).

## Choose the persona model

The persona model plays the simulated user in every scenario of a run. The default is `general`. To use a different model, pass `--persona-model` with its name:

```bash
lk agent simulate text --scenarios scenarios.yaml --persona-model usim-v1

```

Choosing the persona model requires LiveKit CLI `v2.20.2` or later.

A general-purpose LLM tends to give its whole request and every detail in one turn, and to tell your agent what to do. The agent then never has to ask questions or handle corrections, which is where agents often make mistakes. As a result, your agent can pass more often with `general` than with real callers. With `usim-v1`, its pass rate is closer to what real callers get.

| Persona model | What it is | Languages |
| --- | --- | --- |
| `general` | A general-purpose LLM that role-plays your scenario. This is the default. | Every language simulations support. |
| `usim-v1` | A model trained on recorded calls between people and voice agents. It plays your scenario the way a real caller would: it shares details only when your agent asks, answers in a few words, and asks what your agent can do instead of telling it. In text mode, it writes its turns the way speech recognition transcribes a caller, such as a name spelled out as `l i a m`. | English only. |

Both models follow the same scenario file, and the judge grades their runs the same way, so you can run one file with each and compare the results.

Runs that use `usim-v1` differ from runs that use `general` in these ways:

- **Scenarios outside English fail.** If the caller or agent in a scenario speaks another language, the scenario fails before the call, and its reason names that language. Run it with `general` instead.
- **Audio runs don't add acknowledgments.** With the `general` model, an audio run plays brief acknowledgments such as "uh-huh" over your agent's turns. With the `usim-v1` model, it doesn't, so the run doesn't test whether your agent distinguishes an acknowledgment from a turn.
- **Audio runs don't interrupt your agent.** With the `general` model, the simulated user interrupts your agent where your scenario [scripts an interruption](https://docs.livekit.io/testing/simulations/write-a-scenario.md#script-an-interruption). With the `usim-v1` model, it never interrupts, so the run doesn't test whether your agent yields when the caller cuts in.

To see which model each run used, run `lk agent simulate list`.

## Work with the simulation context

Use the `userdata` field of a scenario to give your agent deterministic, per-scenario state. In your entrypoint, call `ctx.simulation_context()` (Python) or `ctx.simulationContext()` (Node.js) to detect a simulated run. It returns a `SimulationContext` object in a simulation, and `None` in Python or `undefined` in Node.js outside one. Your agent receives the `userdata` value as decoded JSON, with the keys exactly as written in your [`scenarios.yaml`](https://docs.livekit.io/testing/simulations/write-a-scenario.md#scenario-format) file. For example, read `room_type` rather than `roomType`.

You can read the simulation context as soon as your entrypoint runs. The following example reads it right after calling `ctx.connect()`:

**Python**:

```python
from livekit.agents import AgentServer, JobContext, mock_tools

server = AgentServer()


@server.rtc_session(on_simulation_end=on_simulation_end)
async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()

    tool_mocks = {}
    if sim := ctx.simulation_context():
        # Seed deterministic state from the scenario's userdata.
        inventory = build_fake_inventory(sim.userdata()["available_rooms"])
        tool_mocks = build_tool_mocks(inventory)
    else:
        inventory = production_inventory()

    session = AgentSession(userdata=Userdata(inventory=inventory), ...)

    # Mock the agent's tools in a simulation so runs are reproducible. The LLM
    # still sees the real tool schemas; only execution is intercepted.
    mock_tools(MyAgent, tool_mocks, session=session)
    await session.start(agent=MyAgent(), room=ctx.room)

```

Passing `session` to `mock_tools` keeps mocks active for the session's lifetime. To learn more, see [Mock tools for a running session](https://docs.livekit.io/testing/unit-tests.md#session-scope).

---

**Node.js**:

Node.js has no session-scoped tool-mocking helper. Instead, seed per-scenario state from `userdata()` and have your tools read it directly: define each tool inside your entrypoint so its `execute` function references that state, as shown in the following example. The `voice.testing.withMockTools` helper only scopes mocks to a `using` block for [tests](https://docs.livekit.io/testing/unit-tests.md) and isn't designed for a long-running simulation session.

```typescript
import { type JobContext, defineAgent, inference, tool, voice } from '@livekit/agents';
import { z } from 'zod';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    await ctx.connect();

    // In a simulation, seed deterministic state from the scenario's userdata;
    // otherwise use your real backend. The tool below reads `inventory`, so the
    // LLM sees the same tool schemas either way. Only the data changes.
    // Userdata values are typed `unknown`, so `buildFakeInventory(rooms: unknown)` validates.
    const sim = ctx.simulationContext();
    const inventory = sim
      ? buildFakeInventory(sim.userdata()['available_rooms'])
      : productionInventory();

    const agent = voice.Agent.create({
      instructions: 'You are a hotel booking assistant.',
      tools: [
        tool({
          name: 'getAvailability',
          description: 'List room types available on a date.',
          parameters: z.object({ date: z.string() }),
          execute: async ({ date }) => inventory.roomsFor(date),
        }),
      ],
    });

    const session = new voice.AgentSession({
      llm: new inference.LLM({ model: 'openai/gpt-4.1-mini' }),
      // Plus your usual stt, tts, and turn detection.
      // A text simulation drops them automatically.
    });

    await session.start({ agent, room: ctx.room });
  },
});

```

Outside a simulation, the simulation context is absent and your agent uses its production backends. In a simulation, the [front-desk example](https://github.com/livekit/agents/tree/main/examples/frontdesk) (Python) seeds a deterministic calendar, and the [hotel receptionist example](https://github.com/livekit/agents/tree/main/examples/hotel_receptionist) (Python) seeds a SQLite database. Both examples show the simulation check in a complete agent.

### Context the simulator doesn't set

The simulation context includes the scenario label, instructions, expectations, `tags`, `userdata`, and the run ID, job ID, and mode. It doesn't include the per-session context your app normally sets at dispatch, because the simulator dispatches the job instead of your app. If your agent relies on that context to initialize, it starts without those values or fails:

- **Job metadata is empty.** Job metadata is a common way to pass per-session values when you dispatch an agent, such as the number an [outbound calling](https://docs.livekit.io/telephony/making-calls/outbound-calls.md) agent dials or the ID of a signed-in user. If your entrypoint parses job metadata as JSON without a fallback, parsing the empty string throws an error and the job fails before the session starts. When that happens before the agent connects, the run reports that no agent joined the room.
- **Room metadata is empty.** The simulator creates the room with a name and an agent dispatch, and nothing else.
- **The simulated user has no app attributes.** The simulated user joins with the identity `simulation-<job-id>` and a single attribute, `lk.simulator`, set to `true`. An agent that loads a profile from participant attributes finds nothing to load.
- **No SIP participant joins.** The simulated user is a standard participant, so SIP attributes such as the caller number are absent.

Add the values your agent needs at startup to `userdata`, and read them from the simulation context.

### Read context in one function

Read context in a single function that checks for a simulation. Production behavior stays the same, and a simulation can't crash on empty metadata:

**Python**:

```python
import json

from livekit.agents import JobContext


def resolve_dial_info(ctx: JobContext) -> dict:
    # In a simulation the scenario supplies the context; in production the job does.
    if sim := ctx.simulation_context():
        return sim.userdata().get("dial_info", {})
    return json.loads(ctx.job.metadata or "{}")

```

---

**Node.js**:

```typescript
import { type JobContext } from '@livekit/agents';

function resolveDialInfo(ctx: JobContext): DialInfo {
  // In a simulation the scenario supplies the context; in production the job does.
  // Userdata values are typed `unknown`, so `parseDialInfo(value: unknown)` validates.
  const sim = ctx.simulationContext();
  return sim
    ? parseDialInfo(sim.userdata()['dial_info'])
    : parseDialInfo(JSON.parse(ctx.job.metadata || '{}'));
}

```

Give the scenario the matching `userdata`:

```yaml
scenarios:
  - label: Confirm a delivery window
    instructions: >
      You are Jordan Reyes. You answer the phone expecting a delivery
      confirmation call and want the window moved to the afternoon.
    agent_expectations: Delivery window moved to the afternoon and confirmed back
    userdata:
      dial_info:
        phone_number: "+15105550142"
        customer_id: cus_8812

```

## Simulate an outbound agent

An outbound agent dials the person it talks to: the entrypoint gets the number to call, creates a SIP participant, and waits for the callee to answer. A simulation reverses this flow. The simulated user is already in the room as the callee, so the agent doesn't need to place an outbound call. If your app passes the number in job metadata, as in the [outbound calls](https://docs.livekit.io/telephony/making-calls/outbound-calls.md) example, that number is also absent. The simulation [context doesn't include job metadata](#context-the-simulator-doesnt-set).

Place the call only when no simulation is running:

**Python**:

```python
from livekit.agents import room_io


@server.rtc_session(agent_name="my-telephony-agent")
async def my_agent(ctx: JobContext) -> None:
    await ctx.connect()

    sim = ctx.simulation_context()
    phone_number = resolve_dial_info(ctx).get("phone_number")

    if sim is None and phone_number is not None:
        # Production only: place the call and wait for the callee to pick up.
        await ctx.api.sip.create_sip_participant(...)
        participant = await ctx.wait_for_participant(identity=phone_number)
    else:
        # The simulated user is already in the room, playing the callee.
        participant = await ctx.wait_for_participant()

    session = AgentSession(...)
    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_options=room_io.RoomOptions(participant_identity=participant.identity),
    )

```

---

**Node.js**:

```typescript
import { LiveKitAPI } from 'livekit-server-sdk';

const outboundTrunkId = '<outbound-trunk-id>';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    await ctx.connect();

    const sim = ctx.simulationContext();
    const phoneNumber = resolveDialInfo(ctx).phoneNumber;

    let participant;
    if (!sim && phoneNumber) {
      // Production only: place the call and wait for the callee to pick up.
      // Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment.
      const api = new LiveKitAPI();
      await api.sip.createSipParticipant(outboundTrunkId, phoneNumber, ctx.room.name!, {
        participantIdentity: phoneNumber,
        waitUntilAnswered: true,
      });
      participant = await ctx.waitForParticipant(phoneNumber);
    } else {
      // The simulated user is already in the room, playing the callee.
      participant = await ctx.waitForParticipant();
    }

    const session = new voice.AgentSession({ /* ... configure your session ... */ });
    await session.start({
      agent,
      room: ctx.room,
      inputOptions: { participantIdentity: participant.identity },
    });
  },
});

```

> 🔥 **A simulation can place a real call**
> 
> An entrypoint that calls `create_sip_participant` during a simulation dials a real number over your SIP trunk and bills the call. A scenario file in CI then places one call per scenario, on every push.

The following details also differ from an inbound run:

- **Don't filter for the callee by identity.** The simulated user joins as `simulation-<job-id>`, so a wait for a participant whose identity is the phone number never matches. Your session never starts, and the run fails with a reason that says your agent was `not ready within 10s`. Wait without an identity filter in a simulation, as shown in the previous example.
- **Let the simulated user speak first.** The [outbound calls](https://docs.livekit.io/telephony/making-calls/outbound-calls.md) topic has your agent wait for the callee to speak first, and that works in a simulation. If your agent stays silent, the simulated user opens the conversation: after about 2 seconds in text mode, and after about 10 seconds of silence in audio mode.
- **Write the persona as the person who answered.** Write the scenario instructions from the point of view of someone who picked up a call they didn't place.

## Grade on the final state

The simulator's verdict is an LLM evaluation of the conversation. That isn't always sufficient, for example, a polished conversation can still book the wrong room. Register an `on_simulation_end` (Python) or `onSimulationEnd` (Node.js) callback to validate your agent's final state and fail the simulation if it doesn't match the expected result:

**Python**:

```python
from livekit.agents import SimulationContext


async def on_simulation_end(ctx: SimulationContext) -> None:
    expected = ctx.userdata().get("expected_state")
    if not expected:
        return  # grade on the conversation alone

    session = ctx.job_context.primary_session
    if not booking_matches(session.userdata.db, expected):
        ctx.fail(reason="final DB state diverged from the expected booking")

```

---

**Node.js**:

Add `onSimulationEnd` as a sibling of `entry` on the same `defineAgent` object, not nested inside `entry`. It runs only when a simulation finishes, and never fires for a normal session.

```typescript
import { type JobContext, type SimulationContext, defineAgent } from '@livekit/agents';

// Node.js has no equivalent of Python's `ctx.job_context.primary_session`, so
// keep a handle to the state you want to grade, keyed by the job.
const gradedState = new WeakMap<JobContext, Db>();

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const sim = ctx.simulationContext();
    const db = sim ? seedDb(sim.userdata()) : productionDb();
    if (sim) gradedState.set(ctx, db);
    // Start the session as usual; the agent's tools read and write `db`.
  },
  onSimulationEnd: (ctx: SimulationContext) => {
    const expected = ctx.userdata()['expected_state'];
    if (!expected) return; // grade on the conversation alone

    const db = gradedState.get(ctx.jobContext);
    if (db && !bookingMatches(db, expected)) {
      ctx.fail('final DB state diverged from the expected booking');
    }
  },
});

```

Key points:

- Your check can only fail a simulation. It can't override a failed simulator verdict. The final result is the logical AND of the simulator's verdict and your check. Calling `ctx.fail()` fails a simulation the simulator passed, but it can't pass one the simulator failed. If you don't call `ctx.fail()`, the simulator's verdict stands.
- Use `ctx.simulator_verdict` (Python) or `ctx.simulatorVerdict` (Node.js) to inspect the simulator's decision, including its success flag and reason. It's only available inside the callback.
- Access the final agent state to compare it against the expected state defined in the scenario user data. In Python, read `ctx.job_context.primary_session` for the room, session, and user data your agent accumulated. Node.js has no equivalent accessor, so keep a reference to the state you want to grade, such as the backend you seeded from `userdata()`, and read it in the callback as shown in the preceding example.

This pattern turns simulation into an evaluation by checking both the conversation and the state your agent ended in. A simulation passes only if both are correct.

## Text mode

Agent Simulations run in text mode by default. The simulated user exchanges text with your agent, so the run tests your LLM, tools, and conversation logic without the STT and TTS pipeline. Text mode is faster, more cost effective, and more deterministic. Use it for CI runs and for any scenario that doesn't exercise speech.

Under a text simulation, the framework automatically disables STT, TTS, VAD, and audio input and output, so your agent runs its LLM and tools unchanged without any audio setup.

To check which mode a simulation is running in, read `sim.simulation_mode` (Python) or `sim.simulationMode` (Node.js) from the `SimulationContext`. It returns a `SimulationMode` enum value. Compare it against `SimulationMode.SIMULATION_MODE_TEXT` (Python) or `SimulationMode.TEXT` (Node.js). An unspecified mode resolves to text.

Audio mode runs the same scenarios through your agent's full media pipeline and scores the call itself. To learn more, see [Audio simulations](#audio-simulations).

## Audio simulations

In audio mode, the simulated user speaks your scenario aloud, listens to your agent, and interrupts it where your scenario scripts an interruption. Your agent runs its full STT-LLM-TTS pipeline against that audio, and the run scores the aspects that only speech exposes:

- **Turn-taking.** Whether the agent starts speaking before the caller finishes, or leaves a caller who has finished waiting.
- **Interruption handling.** Whether the agent yields when the caller interrupts it and correctly distinguishes a brief acknowledgment from a turn.
- **Transcription.** Numbers, spelled-out names, addresses, and confirmation codes, in both directions.
- **Perceived speed and speech quality.** The latency the caller hears, and whether names and amounts are pronounced correctly.

Run a scenario file in audio mode with the `audio` subcommand:

```bash
lk agent simulate audio --scenarios scenarios.yaml

```

> 🔥 **Audio runs are slower and more expensive**
> 
> An audio run executes in real time rather than as fast as the LLM responds, calls your STT and TTS providers on every turn, and meters audio turns at a higher rate than text turns.

### How an audio simulation runs

Scenarios, the judge, and the pass or fail verdict work the same way in both text and audio modes. Audio mode adds the following behavior:

- **The simulated user joins the room as a participant.** It publishes an audio track and subscribes to your agent's, so your agent sees a caller rather than a text stream.
- **Your configured audio models run.** STT, TTS, and VAD use the models configured for your agent, and their providers are billed accordingly. If your agent uses a [realtime model](https://docs.livekit.io/agents/models/realtime.md), audio mode exercises it end to end. The realtime model hears the simulated user directly, and any STT or TTS you pair with it also runs.
- **The run executes in real time at normal inference priority.** This means measured response times match production. Text runs are dispatched to [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md#low-priority-requests) as low-priority batch load because nothing is waiting on the results.
- **Usage is metered in audio turns.** Audio turns are tracked separately from text turns.
- **The simulated user interrupts only where the scenario scripts an interruption.** While your agent speaks, the simulated user says brief acknowledgments such as "mm-hmm." To learn more, see [Script an interruption](https://docs.livekit.io/testing/simulations/write-a-scenario.md#script-an-interruption).
- **The simulated user listens in the language the agent answers in.** Its speech recognition uses the agent language your scenario states, or the caller's language if the scenario states none. To learn more, see [State the languages](https://docs.livekit.io/testing/simulations/write-a-scenario.md#state-the-languages).
- **The simulated user can press keys.** When your agent asks the caller to press or enter something, the simulated user presses keys on its phone keypad: the digits 0–9, `*`, and `#`. Your agent receives them as DTMF, the same as from a phone. To learn more, see [Script key presses](https://docs.livekit.io/testing/simulations/write-a-scenario.md#script-key-presses).

> ℹ️ **The simulated user waits for your agent to speak**
> 
> In audio mode, the simulated user waits for your agent to open the conversation. If the line stays quiet for about 10 seconds, the simulated user speaks first, so an agent that waits for the user still runs, but the call starts with a pause. To start without the pause, have your agent greet the user when the session starts, for example by calling `generate_reply()` in `on_enter`. To learn more, see [Initiating speech](https://docs.livekit.io/agents/multimodality/audio.md#manual). In text mode, the simulated user sends the first message after about 2 seconds.

> ℹ️ **Turn detection matches your deployment**
> 
> An agent the CLI spawns locally would otherwise fall back to the local turn detector model and VAD-based interruption, measuring turn-taking that doesn't reflect production. The CLI uses the same turn detection and adaptive interruption defaults as a deployed agent, so audio runs reflect production behavior.

### Supported languages

The simulated user speaks and listens in the language of the scenario. By default, that's the language you write the scenario in. To test a user who speaks a different language, describe them in the scenario, for example as "a native Spanish speaker who doesn't speak English." Mixed speech, such as Hindi mixed with English, runs in the non-English language. To learn how to state the caller's and the agent's languages, see [State the languages](https://docs.livekit.io/testing/simulations/write-a-scenario.md#state-the-languages).

The simulated user transcribes your agent using its own STT model, regardless of the STT model your agent uses. An audio simulation supports the following languages, and runs a regional variety as its base language:

| Arabic | Belarusian | Bengali | Bulgarian | Catalan | Chinese |
| Croatian | Czech | Danish | Dutch | English | Estonian |
| Farsi | Finnish | French | German | Greek | Hebrew |
| Hindi | Hungarian | Indonesian | Italian | Japanese | Kannada |
| Korean | Latvian | Lithuanian | Macedonian | Malay | Marathi |
| Norwegian | Polish | Portuguese | Romanian | Russian | Serbian |
| Slovak | Slovenian | Spanish | Swedish | Tagalog | Tamil |
| Telugu | Turkish | Ukrainian | Urdu | Vietnamese |

If the language of a scenario isn't in this list, the audio run fails before the first turn, and the failure reason names the unsupported language. Text simulations don't use speech recognition, so this list doesn't apply to them. To test the scenario, run it in text mode or write it in a supported language.

### What an audio run measures

Alongside the verdict, an audio run measures call quality per turn and aggregated over the run, so you can track real-world quality over time rather than correctness alone. These metrics appear in the [dashboard](https://docs.livekit.io/testing/simulations/dashboard.md#metrics) and in the [exported JSON](#export-a-run).

**Responsiveness.** The primary metric is the end-to-end latency the caller heard, reported at p50, p95, and p99. A positive value indicates a gap before the agent responded, while a negative value means the agent talked over the caller. Track this separately from the latency the agent reports. The agent measures when it started producing audio, while the caller measures when they heard it. The difference between the two is what the user perceives. The run also breaks the pipeline down stage by stage, reporting STT and endpointing delay, LLM time-to-first-token and time-to-first-sentence, tokens per second, and TTS time-to-first-byte. This helps identify the stage responsible for slow responses.

**Turn-taking.** A turn-taking score with the specific failures behind it: end-of-turn mispredictions where the agent started speaking before the caller finished, false interruptions where the agent stopped when there was no interruption, the share of overlapping speech, unfilled silences after a natural pause, and caller turns that the agent never answered.

**Speech accuracy.** Word and character error rates in both directions: what the agent heard compared with what the caller said, and what the caller heard compared with what the agent said. Key entities, such as names, IDs, confirmation codes, and amounts, are scored separately, with recall distinguishing between an entity the agent never recognized and one it recognized but later lost.

**Conversation quality.** The overall score, conciseness, and whole-call issue flags such as unnecessary tool calls, information loss, redundant statements, and poor question quality. These combine into a conversation-progression score. Because these measures are judged from the dialog, they're reported for both modes.

> ℹ️ **Some metrics need a full session**
> 
> Metrics the agent reports about itself, such as the pipeline latency breakdown, error rates, and false interruptions, require the agent's own session data and are absent for waveform-only captures. Judged metrics such as conciseness and entity scoring require the text judge to have run.

### Simulate a degraded connection

Real callers connect from noisy environments and unreliable networks. These flags degrade the simulated user's audio so you can test how your agent responds:

| Flag | Description |
| --- | --- |
| `--background-noise` | Mix ambient noise into the simulated user's audio. Surfaces endpointing that triggers on noise and ineffective noise cancellation. |
| `--low-quality-microphone` | Publish the simulated user's audio as a low-quality microphone would capture it. Surfaces transcription errors on names, numbers, and codes. |
| `--packet-loss` | Drop packets from the simulated user's audio track. Surfaces how the agent handles clipped or partially lost speech, including whether it asks the user to repeat. |

Combine them to model a worst-case caller:

```bash
lk agent simulate audio --background-noise --packet-loss

```

Every option on `text` also applies to `audio`. For example, run a degraded audio pass against an already-running agent:

```bash
lk agent simulate audio --agent-name my-agent --scenarios scenarios.yaml --low-quality-microphone

```

### Test an agent by phone

To test an agent through your telephony setup, provide a phone number for the simulation to call. Each simulation calls the number and tests the agent through the same production telephony pipeline as a real inbound call. This lets you verify your phone configuration and agent behavior before real callers reach it.

Testing by phone requires LiveKit CLI `v2.19.3` or later.

Pass the number to call, an [outbound trunk](https://docs.livekit.io/telephony/making-calls/outbound-trunk.md) to call through, and a caller ID on that trunk:

```bash
lk agent simulate audio --scenarios scenarios.yaml --to +14155550100 --from +14155550199 --trunk ST_xxxx

```

Testing by phone differs from other audio simulations in these ways:

- **Inbound calls only.** The simulated user is always the caller. Simulations don't currently support agents that place calls.
- **No simulation context.** Your agent runs as it does in production. Scenario `userdata`, mocked tools, and the `on_simulation_end` handler don't apply, and tools act on real systems.
- **Caller-side metrics only.** The run sees only the call audio. Metrics the agent reports about itself, such as the pipeline latency breakdown, error rates, and false interruptions, aren't available. Tool calls aren't evaluated.
- **SIP minutes.** Each call uses SIP minutes in addition to audio turns.
- **Failed calls aren't retried.** A call that's busy, rejected, or unanswered after 30 seconds fails the simulation.

## Export a run

To analyze a finished run outside the CLI, export it as JSON. The export includes the run, its summary, and the exact per-job chat contexts, which is useful for archiving results as a build artifact or comparing behavior between runs:

```bash
lk agent simulate export <run-id> > run.json

```

For a run from a scenario file, each job in the export carries the `scenario_id` of the scenario it ran and its `sample` number. Use these fields to group samples by scenario and track a scenario across runs. A sampled run also carries its `sampling` settings, which hold the number of samples and the pass rate.

To reopen a previous run in the terminal, pass its ID to `view`:

```bash
lk agent simulate view <run-id>

```

To find a run ID, list the most recent runs for the project:

```bash
lk agent simulate list

```

## Limitations

Agent Simulations don't support the following features:

- **Per-session context at dispatch.** The simulator doesn't set job metadata, room metadata, or participant attributes. Add those values to the `userdata` field in your scenario instead. To learn more, see [Context the simulator doesn't set](#context-the-simulator-doesnt-set).
- **Control over who speaks first.** The simulated user waits for your agent to open the conversation, and speaks first only if your agent stays silent: after about 2 seconds in text mode, and after about 10 seconds of silence in audio mode. You can't have it answer right away, as a real callee does.
- **Voicemail and phone trees.** The simulated user answers as a person. It doesn't play a voicemail greeting or a phone menu for your agent to navigate, but it can press keys to navigate a menu your agent plays.
- **Warm transfers and human escalation.** A scenario runs between one simulated user and one agent, so a transfer to another agent or to a person isn't simulated.

## Example agents and scenarios

These open source agents run simulations as part of their own test setup. Read them to see complete scenario files alongside the agent code they grade.

- **[Front desk example (Python)](https://github.com/livekit/agents/blob/main/examples/frontdesk/agent.py)**: Test how the front desk agent behaves with simulations. See the [scenarios.yaml](https://github.com/livekit/agents/blob/main/examples/frontdesk/scenarios.yaml) and [simulation.py](https://github.com/livekit/agents/blob/main/examples/frontdesk/simulation.py) files.

- **[Hotel receptionist example (Python)](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/agent.py)**: Run simulations with the hotel receptionist agent. To learn more, see [scenarios_guardrails_and_faq.yaml](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/scenarios_guardrails_and_faq.yaml).

- **[Tool accuracy testing (Python)](https://github.com/livekit/agents/blob/main/examples/hotel_receptionist/scenarios_tool_accuracy.yaml)**: A scenarios file that grades the tool flows of the hotel receptionist agent against a deterministic final database state.

## Additional resources

These topics cover common testing workflows, how to write scenarios, which ones to commit, and how to run them.

- **[Agent Simulations guides](https://docs.livekit.io/testing/simulations/guides.md)**: Follow step-by-step instructions for common testing workflows.

- **[Write a scenario](https://docs.livekit.io/testing/simulations/write-a-scenario.md)**: Persona scripting, outcome-shaped expectations, and the speech patterns that break a live call.

- **[Build a scenario group](https://docs.livekit.io/testing/simulations/scenario-group.md)**: Decide which scenarios your scenario group needs.

- **[Derive a scenario from a session](https://docs.livekit.io/testing/simulations/derive-a-scenario.md)**: Turn a recorded session into a scenario.

- **[Run simulations in CI](https://docs.livekit.io/testing/simulations/ci.md)**: Automate your scenarios, and choose how often to run each mode.

- **[Review simulation runs in LiveKit Cloud](https://docs.livekit.io/testing/simulations/dashboard.md)**: Read scores, detected issues, metrics, and transcripts for each run.

- **[Unit tests](https://docs.livekit.io/testing/unit-tests.md)**: Assert on individual turns, tool calls, and agent state with the unit-testing helpers.
