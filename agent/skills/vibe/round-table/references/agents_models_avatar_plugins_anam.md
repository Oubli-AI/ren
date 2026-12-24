LiveKit docs › Build Agents › Models › Virtual avatar › Anam

---

# Anam virtual avatar integration guide

> How to use the Anam virtual avatar plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

[Anam](https://anam.ai/) provides lifelike avatars for realtime conversational AI. You can use the open source Anam integration for LiveKit Agents to enable seamless integration of Anam avatars into your voice AI app.

[Video: Avatar: Evelyn](https://static.livekit.io/video/docs-avatar-demos/demo-anam-expressive.mp4)

### Installation

**Python**:

```shell
uv add "livekit-agents[anam]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-anam

```

### Authentication

The Anam plugin requires an [Anam API key](https://lab.anam.ai/api-keys).

Set `ANAM_API_KEY` in your `.env` file.

### Usage

Use the plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import anam

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
   session = AgentSession(
      # ... stt, llm, tts, etc.
   )

   avatar = anam.AvatarSession(
      persona_config=anam.PersonaConfig(
         name="...",  # Name of the avatar to use.
         avatarId="...",  # ID of the avatar to use. See "Avatar setup" for details.
      ),
   )

   # Start the avatar and wait for it to join
   await avatar.start(session, room=ctx.room)

   # Start your agent session with the user
   await session.start(
      # ... room, agent, room_options, etc....
   )

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as anam from '@livekit/agents-plugin-anam';

const session = new voice.AgentSession({
   // ... stt, llm, tts, etc.
});

const avatar = new anam.AvatarSession({
   personaConfig: {
      name: "...",  // Name of the avatar to use.
      avatarId: "...",  // ID of the avatar to use. See "Avatar setup" for details.
   },
});

// Start the avatar and wait for it to join
await avatar.start(session, room);

// Start your agent session with the user
await session.start(
   // ... room, agent, room_options, etc.
);

```

Preview the avatar in the [Agent Console](https://docs.livekit.io/testing/agent-console.md) or a frontend [starter app](https://docs.livekit.io/agents/start/frontend.md#starter-apps) that you build.

### Avatar setup

You can use stock avatars provided by Anam or create your own custom avatars using Anam Lab.

- **Stock Avatars**: Browse a collection of ready-to-use avatars in the [Avatar Gallery](https://docs.anam.ai/resources/avatar-gallery).
- **Custom Avatars**: Create your own personalized avatar using [Anam Lab](https://lab.anam.ai/avatars).

To use a stock avatar, copy the avatar ID from the gallery and use it in your `PersonaConfig`. For custom avatars, create them in the lab and use the generated avatar ID.

### Director notes

Available in:
- [ ] Node.js
- [x] Python

Director notes set a baseline expressive style for the avatar and control how strongly it performs that style.

> ℹ️ **Cara 4 avatars only**
> 
> Director notes apply only to avatars using the Cara 4 model.

To use director notes, set `avatarModel` to `cara-4` and pass a `DirectorNotes` object to your `PersonaConfig`:

```python
from livekit.plugins import anam

avatar = anam.AvatarSession(
   persona_config=anam.PersonaConfig(
      name="...",
      avatarId="...",
      avatarModel="cara-4",
      directorNotes=anam.DirectorNotes(
         presetStyle="warm",
         expressivity=0.7,
      ),
   ),
)

```

Choose a built-in style with `presetStyle` or provide your own with `customStylePrompt`. For the full list of preset styles, see [Anam director notes](https://anam.ai/docs/personas/director-notes).

### AI disclosure

Available in:
- [ ] Node.js
- [x] Python

Anam can render a burnt-in watermark on the avatar video to visually disclose that the video is AI-generated. This helps you meet AI transparency obligations such as those under EU AI Act Article 50, which requires disclosing synthetic content to users.

The watermark is off by default. Set `show_ai_avatar_disclosure` to `True` on `SessionOptions` to turn it on:

```python
from livekit.plugins import anam

avatar = anam.AvatarSession(
   persona_config=anam.PersonaConfig(
      name="...",
      avatarId="...",
   ),
   session_options=anam.SessionOptions(
      show_ai_avatar_disclosure=True,
   ),
)

```

> ℹ️ **You are responsible for your own compliance**
> 
> The watermark is one transparency measure. LiveKit and Anam don't provide legal advice, so confirm what your use case requires under any applicable regulations.

### Parameters

This section describes some of the available parameters. See the [plugin reference](https://docs.livekit.io/reference/python/livekit/plugins/anam/index.html#livekit.plugins.anam.AvatarSession) for a complete list of all available parameters.

- **`persona_config`** _(anam.PersonaConfig)_: Configuration for the avatar to use.

- - **`name`** _(string)_: Name of the avatar to use. See [Avatar setup](#avatar-setup) for details.
- - **`avatarId`** _(string)_: ID of the avatar to use. See [Avatar setup](#avatar-setup) for details.
- - **`avatarModel`** _(string)_ (optional): Avatar model version, for example `cara-4`. Required to use [director notes](#director-notes). Omit to use the avatar's default model.
- - **`directorNotes`** _(anam.DirectorNotes)_ (optional): Baseline expressive style for the avatar. Cara 4 only. See [Director notes](#director-notes).
  - - **`presetStyle`** _(string)_ (optional): A built-in expressive style, such as `warm` or `happy`. Mutually exclusive with `customStylePrompt`.
  - - **`customStylePrompt`** _(string)_ (optional): A free-form expressive style prompt. Mutually exclusive with `presetStyle`.
  - - **`expressivity`** _(float)_ (optional): How strongly the avatar performs the style, from `0` to `1`. Omit to use Anam's default.

- **`avatar_participant_name`** _(string)_ (optional) - Default: `anam-avatar-agent`: The participant name to use for the avatar.

- **`session_options`** _(anam.SessionOptions)_ (optional): Per-session output options. Omit to use the avatar model's default output size. See Anam's [video options guide](https://anam.ai/docs/personas/session/video) for each avatar model's default and supported sizes. In Node.js, use `sessionOptions` with `videoWidth` and `videoHeight`.

- - **`video_width`** _(int)_ (optional) - Default: `None`: Output video width in pixels. Set together with `video_height` (both or neither). Supported pairs are model-dependent, and Anam rejects an unsupported pair with an HTTP 400.
- - **`video_height`** _(int)_ (optional) - Default: `None`: Output video height in pixels. Set together with `video_width`.
- - **`show_ai_avatar_disclosure`** _(bool)_ (optional) - Default: `None`: Render a burnt-in watermark disclosing that the video is AI-generated. Omit to use Anam's default (no watermark). See [AI disclosure](#ai-disclosure).

## Additional resources

The following resources provide more information about using Anam with LiveKit Agents.

- **[Anam API docs](https://docs.anam.ai/third-party-integrations/livekit)**: Anam's LiveKit integration docs.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: A virtual workbench to test your avatar agent.

- **[Frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps)**: Ready-to-use frontend apps with avatar support.

---

This document was rendered at 2026-12-24T14:31:36.481Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/avatar/plugins/anam.md](https://docs.livekit.io/agents/models/avatar/plugins/anam.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).