LiveKit docs › Build Agents › Models › Virtual avatar › Simli

---

# Simli virtual avatar integration guide

> How to use the Simli virtual avatar plugin for LiveKit Agents.

Available in:
- [ ] Node.js
- [x] Python

## Overview

[Simli](https://simli.com/) provides realtime low-latency video avatars. You can use the open source Simli integration for LiveKit Agents to add virtual avatars to your voice AI app.

[Video: Face: d2a5c7c6-fed9-4f55-bcb3-062f7cd20103](https://static.livekit.io/video/docs-avatar-demos/demo-simli-expressive.mp4)

### Installation

Install the plugin from PyPI:

```shell
uv add "livekit-agents[simli]~=1.8"

```

### Authentication

The Simli plugin requires a [Simli API key](https://app.simli.com/apikey).

Set `SIMLI_API_KEY` in your `.env` file.

### Usage

Use the plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import simli

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
   session = AgentSession(
      # ... stt, llm, tts, etc.
   )

   avatar = simli.AvatarSession(
      simli_config=simli.SimliConfig(
         api_key=os.getenv("SIMLI_API_KEY"),
         face_id="...",  # ID of the Simli face to use for your avatar. See "Face setup" for details.
      ),
   )

   # Start the avatar and wait for it to join
   await avatar.start(session, room=ctx.room)

   # Start your agent session with the user
   await session.start(
      # ... room, agent, room_options, etc....
   )

```

Preview the avatar in the [Agent Console](https://docs.livekit.io/testing/agent-console.md) or a frontend [starter app](https://docs.livekit.io/agents/start/frontend.md#starter-apps) that you build.

### Face setup

The Simli plugin requires a face from which to generate the avatar. You can choose a face from the [default library](https://app.simli.com/create/from-existing) or [upload your own](https://app.simli.com/faces).

Include the face ID in the `SimliConfig` when you create the `AvatarSession`.

### Emotions

Simli supports [configurable emotions](https://docs.simli.com/emotions). By default, the avatar uses the default emotion for the face. To override it, pass an `emotion_id` to the `SimliConfig` when you create the `AvatarSession`.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/simli/index.html#livekit.plugins.simli.AvatarSession) for a complete list of all available parameters.

- **`simli_config`** _(simli.SimliConfig)_ (optional): Configuration for the Simli face to use.

- - **`face_id`** _(string)_: ID of the Simli face to use. See [Face setup](#face-setup) for details.
- - **`emotion_id`** _(string)_ (optional): ID of the Simli emotion to use. If you don't set it, the plugin sends the plain face ID, and Simli uses the default emotion for the face. See [Emotions](#emotions) for details.

- **`avatar_participant_name`** _(string)_ (optional) - Default: `simli-avatar-agent`: The name of the participant to use for the avatar.

## Additional resources

The following resources provide more information about using Simli with LiveKit Agents.

- **[Python package](https://pypi.org/project/livekit-plugins-simli/)**: The `livekit-plugins-simli` package on PyPI.

- **[Plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/simli/index.html)**: Reference for the Simli avatar plugin.

- **[GitHub repo](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-simli)**: View the source or contribute to the LiveKit Simli avatar plugin.

- **[Simli API docs](https://docs.simli.com/)**: Simli's API docs.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: A virtual workbench to test your avatar agent.

- **[Frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps)**: Ready-to-use frontend apps with avatar support.

---

This document was rendered at 2026-12-24T14:31:36.909Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/avatar/plugins/simli.md](https://docs.livekit.io/agents/models/avatar/plugins/simli.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).