LiveKit docs › Build Agents › Models › LLM › Hosted by LiveKit

---

# Hosted by LiveKit

> A fast, open-weight LLM hosted on LiveKit Inference and recommended as the default for voice agents.

- **[Use in Agent Builder](https://cloud.livekit.io/projects/p_/agents/builder/new?llm=google%2Fgemma-4-31b-it)**: Create a new agent in your browser using google/gemma-4-31b-it

## Overview

LiveKit hosts a fast, open-weight model through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) and tunes the deployment for the low latency that voice agents need, making it the recommended default LLM for your agents. You don't manage a separate provider API key, and usage and rate limits are handled through LiveKit Cloud. See the [pricing page](https://livekit.com/pricing/inference#llm) for current rates.

## LiveKit Inference

Use [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md) to access LiveKit's open-weight hosted models.

A checkmark in the **EU endpoint** column in the following tables means the model has a dedicated EU endpoint, in addition to the global endpoint. To learn more, see [Data residency](https://docs.livekit.io/agents/models/inference.md#data-residency).

| Model family | Model name | Model ID | EU endpoint |
| ------------- | ---------- | -------- | ------ |
| Gemma | Gemma 4 31B | `google/gemma-4-31b-it` | ✓ |

### Usage

To use LiveKit hosted models, use the `LLM` class from the `inference` module. You can use this LLM in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md):

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
        extra_kwargs={
            "max_completion_tokens": 1000
        }
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({ 
        model: "google/gemma-4-31b-it",
        modelOptions: { 
            max_completion_tokens: 1000 
        }
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

```

### Parameters

The following are parameters for configuring LiveKit open-weight hosted models with LiveKit Inference. For model behavior parameters like `temperature` and `max_completion_tokens`, see [model parameters](#model-parameters).

- **`model`** _(string)_: The model ID from the [models list](#inference).

- **`provider`** _(string)_ (optional): Deprecated. Support for provider pinning ends on **March 1, 2027**. Omit `provider` to let LiveKit route requests and use fallback providers. See [provider pinning deprecation](https://docs.livekit.io/agents/models/inference.md#provider-pinning) for migration guidance.

- **`extra_kwargs`** _(dict)_ (optional): Additional parameters to pass to the (OpenAI-compatible) Chat Completions API, such as `max_tokens` or `temperature`. See [model parameters](#model-parameters) for supported fields.

In Node.js this parameter is called `modelOptions`.

#### Model parameters

Pass the following parameters inside `extra_kwargs` (Python) or `modelOptions` (Node.js). For more details about each parameter in the list, see [Inference parameters](https://docs.livekit.io/reference/agents/inference-llm-parameters.md).

| Parameter | Type | Default | Notes |
| --- | --- | --- | --- |
| temperature | `float` | `1` | Controls the randomness of the model's output. Valid range: `0`-`2`. Not supported by reasoning models. |
| top_p | `float` | `1` | Alternative to `temperature`. Valid range: `0`-`1`. Not supported by reasoning models. |
| max_tokens | `int` |  | Maximum tokens to generate. Use `max_completion_tokens` for newer models. |
| max_completion_tokens | `int` |  | Maximum tokens to generate, including reasoning tokens. Preferred over `max_tokens` for newer models. |
| frequency_penalty | `float` | `0` | Reduces the model's likelihood to repeat the same line verbatim. Valid range: `-2.0`-`2.0`. Not supported by reasoning models. |
| presence_penalty | `float` | `0` | Increases the model's likelihood to talk about new topics. Valid range: `-2.0`-`2.0`. Not supported by reasoning models. |
| seed | `int` |  | Enables deterministic sampling. The system makes a best effort to return the same result for identical requests. |
| stop | `str | list[str]` |  | Sequences that stop generation. Up to 4 sequences. |
| n | `int` |  | Number of completions to generate. Not supported by reasoning models. |
| logprobs | `bool` |  | Returns log probabilities of each output token. Not supported by reasoning models. |
| top_logprobs | `int` |  | Number of most likely tokens to return at each position. Valid range: `0`-`20`. Requires `logprobs: true`. Not supported by reasoning models. |
| logit_bias | `dict[str, int]` |  | Adjusts likelihood of specified tokens appearing in the output. Not supported by reasoning models. |
| parallel_tool_calls | `bool` |  | Whether the model can make multiple tool calls in a single response. |
| tool_choice | `ToolChoice | Literal['auto', 'required', 'none']` | `"auto"` | Controls how the model uses tools. |
| reasoning_effort | `str` | `"none"` | Enables reasoning when set to any value other than `none`. Gemma doesn't support multiple reasoning levels, so unlike other reasoning models, the value itself doesn't control effort — any non-`none` string turns reasoning on. |
| add_generation_prompt | `bool` | `true` | Whether to append the assistant generation prompt to the chat template, signaling the model to begin its response. Set to `false` to omit it. Specific to open-weight models. |
| continue_final_message | `bool` | `false` | Whether to continue the final message in the conversation instead of starting a new turn. Useful for prefilling the start of the model's response. Cannot be used together with `add_generation_prompt`. Specific to open-weight models. |

### String descriptors

As a shortcut, you can also pass a [model ID](#inference) directly to the `llm` argument in your `AgentSession`:

**Python**:

```python
from livekit.agents import AgentSession

session = AgentSession(
    llm="google/gemma-4-31b-it",
    # ... tts, stt, vad, turn_handling, etc.
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "google/gemma-4-31b-it",
    // ... tts, stt, vad, turnHandling, etc.
});

```

## Prompting Gemma

Gemma 4 31B can match or outperform OpenAI GPT models, including GPT-Realtime, in a voice agent, but it follows instructions more literally. GPT models often act on the intent of a prompt and skip instructions that are vague, outdated, or contradictory, while Gemma follows them as written.

The [prompting guide](https://docs.livekit.io/agents/start/prompting.md#writing-reliable-instructions) covers the practices that help every model, while this section covers issues specific to Gemma.

If you switch an existing agent to Gemma, you need to update your prompt instructions as well, keeping the following guidance in mind:

- **Hidden prompt issues become visible.** If you've iterated on a prompt for a while, it might contain wrong or outdated instructions that other models ignored. Gemma follows them, so several issues can appear at once.
- **Conflicting instructions need to agree.** Your main prompt, tool descriptions, and tool results all instruct the model. When two of them disagree, Gemma might follow either one.
- **Vague instructions need explicit steps.** "Handle transfers gracefully" isn't enough. Write instructions in the form "if X happens, do Y, then say Z."

### Match the prompt to the tool schema

When the model has no value for an optional tool argument, it should send `null`. In Node.js, declare optional arguments with `.nullish()` so that `null` is accepted.

A prompt rule like "never send null" or "omit unknown values" contradicts this, and Gemma follows the rule. It fills the field with a placeholder such as `"unknown"` or `"null"` instead, which fails in one of two ways:

- **The placeholder is saved as real data.** In a string argument, `"unknown"` is a valid string, so the call succeeds and your tool records "unknown" as the user's answer.
- **The call is rejected.** In a date, enum, or number argument, the placeholder isn't a valid value, so the SDK rejects the call with an [argument error](#gemma-argument-errors).

Remove any rule like this from your prompt, and tell the model to send `null` instead. The [starter prompt block](#gemma-starter-prompt) includes these rules.

### Handle argument errors

When a tool call has invalid arguments, the SDK doesn't run the tool and returns the validation error to the model. Gemma can tell the user that the action failed, or that it succeeded, without trying again. Tell the model how to recover:

```markdown
If a tool returns an argument error, the action did not run. Correct the arguments and call the tool again. If a required fact is missing, ask the user for it instead of making one up.

```

### Repeat schema details in descriptions

The Gemma chat template can drop some schema details before they reach the model, including `enum` values on fields that accept `null` and `format: date`. Copy these details into each parameter's description. For example, describe a role parameter as `role: driver | passenger | witness` and a date parameter as `Date in YYYY-MM-DD format`. Keep the original schema and validation in place.

### Prompts written for OpenAI realtime models

OpenAI realtime models, such as `gpt-realtime`, get a looser tool schema that lets the model leave out optional arguments. A rule like "omit unknown values" works there but conflicts with the strict schema Gemma gets in Python. Check every prompt rule about tool arguments against the [tool schema](#gemma-tool-schema).

### Starter prompt block

Add the following block to your agent's prompt. Rename `update_record` to match your own tool, replace the boundary with your own rules, and remove any older rules that contradict the block. The tool-call rules assume that your optional arguments accept `null`, as described in [Match the prompt to the tool schema](#gemma-tool-schema), and that the model has the [current date](https://docs.livekit.io/agents/start/prompting.md#dates-and-times).

```markdown
# Tool calls

- For an optional argument that you don't need, send null. Don't invent a value.
- Write dates as YYYY-MM-DD, and only when the user gave the date.
- Never send "", "null", "None", or "unknown" as a value.
- Send true and false without quotes.
- If a tool returns an argument error, the action did not run. Correct the arguments and call the tool again. If a required fact is missing, ask the user for it instead of making one up.

# Turns and records

- Ask one question, then end your turn and wait for the answer.
- Save a fact only after the user says it. Don't guess missing details.
- When the user corrects a fact, call update_record before you confirm the change.
- Don't say that an action is complete until a tool result confirms it.

# Boundaries

- Never end the call unless a transfer has completed.

```

### Switch an existing agent

To move an existing agent to Gemma:

1. Run your [tests](https://docs.livekit.io/testing/overview.md) or [simulations](https://docs.livekit.io/testing/simulations.md) on Gemma with your current prompt, and collect the failures.
2. For each failure, find the instruction Gemma followed or the step the prompt left out, and fix the prompt or tool description.
3. Run the tests again until they pass.
4. Test [dates and times](https://docs.livekit.io/agents/start/prompting.md#dates-and-times) separately, including a user in another timezone and "tomorrow" late in the day.

A coding agent can run this loop for you. With LiveKit's [Agent Skills and Docs MCP server](https://docs.livekit.io/intro/coding-agents.md) installed, ask it to switch your agent to Gemma, run `lk agent simulate`, and fix the prompt until the scenarios pass.

## Additional resources

The following resources provide more information about using open-weight hosted models with LiveKit Agents.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents.

- **[Workflows](https://docs.livekit.io/agents/logic/workflows.md)**: How to model repeatable, accurate tasks with multiple agents.

- **[Tool definition and usage](https://docs.livekit.io/agents/build/tools.md)**: Let your agents call external tools and more.

- **[Inference pricing](https://livekit.com/pricing/inference)**: The latest pricing information for all models in LiveKit Inference.

---

This document was rendered at 2026-12-24T14:31:38.260Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/llm/livekit.md](https://docs.livekit.io/agents/models/llm/livekit.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).