LiveKit docs › Build Agents › Models › Realtime › Additional models › ThunderPhone

---

# ThunderPhone plugin guide

> How to use ThunderPhone voice agents as a realtime model with LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

[ThunderPhone](https://thunderphone.com) runs voice agents that handle speech recognition, the language model, the voice, and turn-taking in a single service. Use the ThunderPhone plugin to run a ThunderPhone voice agent as the realtime model in an `AgentSession`, while LiveKit handles the room, transport, and telephony.

### Installation

Install the ThunderPhone plugin:

```shell
uv add "livekit-agents[thunderphone]~=1.8"

```

### Authentication

The ThunderPhone plugin requires a secret API key that starts with `sk_live_`. To create one, see ThunderPhone's [API keys guide](https://thunderphone.com/docs/guides/api-keys). Set `THUNDERPHONE_API_KEY` as a variable in your `.env` file:

```shell
THUNDERPHONE_API_KEY=<your-thunderphone-api-key>

```

### Usage

Use ThunderPhone in an `AgentSession`. For example, you can use it in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

A ThunderPhone session runs either a saved agent that you configure on ThunderPhone, or an inline session that you configure from your LiveKit agent.

#### Saved agent

Pass the ID of a saved ThunderPhone agent with `agent_id`. The saved agent's prompt, voice, engine, languages, tools, and greeting come from ThunderPhone. The plugin doesn't send your LiveKit agent's instructions or tools.

```python
from livekit.agents import AgentSession
from livekit.plugins import thunderphone

session = AgentSession(
    llm=thunderphone.RealtimeModel(agent_id=12),
)

```

#### Inline session

Omit `agent_id` and choose an engine with `model` and a voice with `voice`. Instructions and tools come from your LiveKit agent, and [function tools](https://docs.livekit.io/agents/logic/tools.md) run in your agent.

```python
from livekit.agents import AgentSession
from livekit.plugins import thunderphone

session = AgentSession(
    llm=thunderphone.RealtimeModel(model="bolt", voice="olivia"),
)

```

ThunderPhone fixes an inline session's instructions and tools when the call starts. If your agent [hands off](https://docs.livekit.io/agents/logic/agents-handoffs.md) to an agent with different instructions or tools, the plugin ends the ThunderPhone call and starts a new one with the new configuration. With a saved agent, handoffs keep the same call.

### Parameters

This section describes some of the available parameters. For a complete reference of all available parameters, see the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/thunderphone/index.html#livekit.plugins.thunderphone.RealtimeModel).

- **`agent_id`** _(int | str)_ (optional): ID of a saved ThunderPhone agent. You can't combine it with the `model` or `voice` parameter. The saved agent sets its own engine and voice.

- **`model`** _(str)_ (optional): Engine to use for an inline session.

Valid values are: `spark`, `bolt`, `storm`.

- **`voice`** _(str)_ (optional): ThunderPhone voice for an inline session. For available voices, see ThunderPhone's [voice library](https://thunderphone.com/docs/guides/voice-library).

- **`language`** _(str)_ (optional): Primary language hint for an inline session, such as `es`. For available languages, see ThunderPhone's [supported languages](https://thunderphone.com/docs/guides/supported-languages).

- **`caller_number`** _(str)_ (optional): Phone number the call came from, when the session handles a phone call. ThunderPhone shows it as the "from" number in its call history.

- **`callee_number`** _(str)_ (optional): Phone number the caller dialed. ThunderPhone shows it as the "to" number in its call history.

- **`live_transcripts`** _(bool)_ (optional) - Default: `False`: Enables streaming transcript fragments while the caller is still speaking. ThunderPhone bills live transcripts separately. When set to `False`, the plugin produces one transcript per caller turn.

## Call events

The ThunderPhone realtime session emits events from the ThunderPhone call, in addition to the standard session events:

- The `thunderphone_call_event` event fires for every ThunderPhone call event, such as a transfer, a keypad press, or ignored speech.
- The `thunderphone_call_ended` event fires when the call ends. The session then closes.

Each event handler receives the raw ThunderPhone event. After the session connects, the `call_id` attribute of the session holds the ThunderPhone call ID. Use it to look up the recording and transcript for the call on ThunderPhone.

To subscribe to call events, use the agent's `realtime_llm_session` property:

```python
import logging
from typing import Any

from livekit.agents import Agent
from livekit.plugins import thunderphone

logger = logging.getLogger("agent")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice AI assistant.")

    async def on_enter(self) -> None:
        rt_session = self.realtime_llm_session
        if not isinstance(rt_session, thunderphone.RealtimeSession):
            return

        def on_call_ended(event: dict[str, Any]) -> None:
            logger.info("ThunderPhone call %s ended: %s", rt_session.call_id, event)

        rt_session.on("thunderphone_call_ended", on_call_ended)

```

## Considerations

ThunderPhone has some differences from other realtime model plugins:

- Turn detection runs on ThunderPhone and is always on. You can't turn it off or replace it with LiveKit turn detection.
- Replies always use the instructions and tools set for the session. ThunderPhone ignores per-reply instructions, so a call to `generate_reply()` with the `instructions` parameter generates a normal reply, and the plugin logs a warning.
- The session doesn't reconnect after the connection closes, because each connection is a separately billed ThunderPhone call.

## Additional resources

The following resources provide more information about using ThunderPhone with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-thunderphone/)**: The `livekit-plugins-thunderphone` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/thunderphone/index.html#livekit.plugins.thunderphone.RealtimeModel)**: Reference for the ThunderPhone realtime model.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-thunderphone)**: View the source or contribute to the LiveKit ThunderPhone plugin.

- **[ThunderPhone docs](https://thunderphone.com/docs/guides/use-with-livekit)**: ThunderPhone's guide to using ThunderPhone with LiveKit.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Get started with LiveKit Agents and ThunderPhone.

---

This document was rendered at 2026-12-24T14:31:39.552Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/realtime/thunderphone.md](https://docs.livekit.io/agents/models/realtime/thunderphone.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).