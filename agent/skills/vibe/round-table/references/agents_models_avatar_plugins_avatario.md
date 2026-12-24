LiveKit docs › Build Agents › Models › Virtual avatar › Avatario

---

# Avatario Realtime Avatar integration guide

> How to use the Avatario virtual avatar plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

[Avatario's](https://avatario.ai/) Realtime Avatars let you create your own avatar that can participate in live, interactive conversations. You can use the open-source Avatario integration for LiveKit Agents in your voice AI app.

[Video: Avatar: 6d47156b-0cff-4ec5-8628-a0fc9e1e2899](https://static.livekit.io/video/docs-avatar-demos/demo-avatario-expressive.mp4)

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[avatario]~=1.8"

```

### Authentication

The Avatario plugin requires an [Avatario API key](https://avatario.ai/docs/authentication).

Set `AVATARIO_API_KEY` in your `.env` file.

### Avatar setup

The Avatario plugin requires an avatar ID, which can either be set as the `AVATARIO_AVATAR_ID` environment variable or as the `avatar_id` argument in the avatar session. You can choose an avatar on the Avatario [dashboard](https://avatario.ai/dashboard/).

### Usage

Use the plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import avatario

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
   session = AgentSession(
      # ... stt, llm, tts, etc.
   )

   avatar = avatario.AvatarSession(
      avatar_id="...",  # ID of the Avatario avatar to use. See "Avatar setup" for details.
   )

   # Start the avatar and wait for it to join
   await avatar.start(session, room=ctx.room)

   # Start your agent session with the user
   await session.start(
      # ... room, agent, room_options, etc....
   )

```

Preview the avatar in the [Agent Console](https://docs.livekit.io/testing/agent-console.md) or a frontend [starter app](https://docs.livekit.io/agents/start/frontend.md#starter-apps) that you build.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/avatario/index.html#livekit.plugins.avatario.AvatarSession) for a complete list of all available parameters.

- **`avatar_id`** _(string)_ (optional) - Environment: `AVATARIO_AVATAR_ID`: ID of the Avatario avatar to use. Required if the environment variable isn't set. See [Avatar setup](#avatar) for details.

- **`avatar_participant_name`** _(string)_ (optional) - Default: `avatario-avatar-agent`: The name of the participant to use for the avatar.

## Additional resources

The following resources provide more information about using Avatario with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-avatario/)**: The `livekit-plugins-avatario` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/avatario/index.html)**: Reference for the Avatario avatar plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-avatario)**: View the source or contribute to the LiveKit Avatario avatar plugin.

- **[Avatario API docs](https://avatario.ai/docs)**: Avatario's API docs.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: A virtual workbench to test your avatar agent.

- **[Frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps)**: Ready-to-use frontend apps with avatar support.

---

This document was rendered at 2026-12-24T14:31:36.579Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/avatar/plugins/avatario.md](https://docs.livekit.io/agents/models/avatar/plugins/avatario.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).