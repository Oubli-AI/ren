LiveKit docs › Build Agents › Models › Virtual avatar › Protoface

---

# Protoface virtual avatar integration guide

> How to use the Protoface virtual avatar plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

[Protoface](https://protoface.com/) provides virtual avatars that can participate in live, interactive conversations. You can use the open source Protoface integration for LiveKit Agents to add virtual avatars to your voice AI app.

[Video: Avatar: Sarah](https://static.livekit.io/video/docs-avatar-demos/demo-protoface-expressive.mp4)

## Quick reference

This section includes a basic usage example and some reference material. For links to more detailed documentation, see [Additional resources](#additional-resources).

### Installation

**Python**:

```shell
uv add "livekit-agents[protoface]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-protoface

```

### Authentication

The Protoface plugin requires a [Protoface API key](https://protoface.com/).

Set `PROTOFACE_API_KEY` in your `.env` file.

### Usage

Use the plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import protoface

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = protoface.AvatarSession(
        avatar_id="av_stock_001",  # ID of the Protoface avatar to use
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    # Start your agent session with the user
    await session.start(
        # ... room, agent, room_options, etc.
    )

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as protoface from '@livekit/agents-plugin-protoface';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new protoface.AvatarSession({
   avatarId: 'av_stock_001',  // ID of the Protoface avatar to use
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start({
   // ... room, agent, room_options, etc.
});

```

Preview the avatar in the [Agent Console](https://docs.livekit.io/testing/agent-console.md) or a frontend [starter app](https://docs.livekit.io/agents/start/frontend.md#starter-apps) that you build.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/protoface/index.html#livekit.plugins.protoface.AvatarSession) for a complete list of all available parameters.

- **`avatar_id`** _(string)_ (optional) - Default: `av_stock_001`: ID of the Protoface avatar to use. Learn more in the [Protoface documentation](https://docs.protoface.com/guides/avatars).

- **`api_key`** _(string)_ (optional): Protoface API key. Defaults to the `PROTOFACE_API_KEY` environment variable.

- **`max_duration_seconds`** _(int)_ (optional): Maximum session duration in seconds. Protoface applies the lower of this value and your account plan limit.

- **`avatar_participant_identity`** _(string)_ (optional) - Default: `protoface-avatar-agent`: The identity of the participant to use for the avatar.

- **`avatar_participant_name`** _(string)_ (optional) - Default: `protoface-avatar-agent`: The name of the participant to use for the avatar.

## Additional resources

The following resources provide more information about using Protoface with LiveKit Agents.

- **[Protoface docs](https://docs.protoface.com/)**: Protoface's full docs site.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: A virtual workbench to test your avatar agent.

- **[Frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps)**: Ready-to-use frontend apps with avatar support.

---

This document was rendered at 2026-12-24T14:31:37.017Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/avatar/plugins/protoface.md](https://docs.livekit.io/agents/models/avatar/plugins/protoface.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).