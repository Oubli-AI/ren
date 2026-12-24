LiveKit docs › Build Agents › Prebuilt components › Prebuilt tasks › GetAddressTask

---

# GetAddressTask

> Collect and validate a complete mailing address from the user with international format support.

Available in:
- [ ] Node.js
- [x] Python

## Overview

Use `GetAddressTask` to collect and validate a complete mailing address from the user. The task supports international addresses and automatically normalizes spoken address formats.

`GetAddressTask` handles the following:

- Accepts addresses from any country and normalizes different address formats.
- Converts words like "dash" and "apostrophe" into symbols (`-`, `'`), and spelled-out numbers into numerals.
- Processes postal codes digit-by-digit.
- Prompts for address components in order: street address, unit number (if applicable), locality, and country.

The task returns a `GetAddressResult` data class with one field: `address`.

### Usage

The following example uses `GetAddressTask` to collect a user's mailing address:

```python
from livekit.agents.beta.workflows import GetAddressTask
from livekit.agents import Agent, function_tool, RunContext
    
@function_tool()
async def collect_shipping_address(context: RunContext) -> str:
    """Collect the user's shipping address"""
    address_result = await GetAddressTask(
        chat_ctx=context.session.chat_ctx,
        extra_instructions="Emphasize that this is for shipping purposes and accuracy is important."
    )
    
    return f"Shipping address recorded: {address_result.address}"

```

### Parameters

For a full list of parameters, see the [GetAddressTask reference](https://docs.livekit.io/reference/python/livekit/agents/beta/workflows/index.html#livekit.agents.beta.workflows.GetAddressTask).

- **`extra_instructions`** _(string)_ (optional): Additional instructions to append to the task's default instructions.

- **`chat_ctx`** _(ChatContext)_ (optional): The conversation history the task-specific LLM sees. If you omit it, the task runs with an empty context, with no memory of what was said earlier in the session. Pass the primary agent's chat context so the task can refer to prior turns and, when used inside a task group, so exchanges are summarized back into the main context.

- **`require_confirmation`** _(bool)_ (optional): Whether to read the address back to the user to confirm it before finalizing the task. For audio sessions this defaults to `True`, for text it defaults to `False`.

- **`require_explicit_ask`** _(bool)_ (optional) - Default: `False`: Whether the task must explicitly ask for the address before recording it. By default, the task can use an address from `chat_ctx` if the user mentioned it earlier in the session. Set to `True` to require the task to ask for the address first.

- **`tools`** _(list)_ (optional): Additional tools available to the task. Use this to add or substitute function tools.

---

This document was rendered at 2026-12-24T14:31:43.173Z.
For the latest version of this document, see [https://docs.livekit.io/agents/prebuilt/tasks/get-address.md](https://docs.livekit.io/agents/prebuilt/tasks/get-address.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).