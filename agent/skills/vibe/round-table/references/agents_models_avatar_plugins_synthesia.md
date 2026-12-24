LiveKit docs › Build Agents › Models › Virtual avatar › Synthesia

---

# Synthesia virtual avatar integration guide

> How to use the Synthesia virtual avatar plugin for LiveKit Agents.

Available in:
- [x] Node.js
- [x] Python

## Overview

[Synthesia](https://www.synthesia.io/) provides interactive avatars that lip-sync your agent's speech in realtime. You can use the open source Synthesia integration for LiveKit Agents to add virtual avatars to your voice AI app.

The plugin loads up to five avatars for each session. You can change the avatar during a conversation without a new connection. For details, see [Swapping avatars](#swapping-avatars).

[Video: Avatar: Noa](https://static.livekit.io/video/docs-avatar-demos/demo-synthesia-expressive.mp4)

## Quick reference

This section includes a basic usage example and some reference material. For links to more detailed documentation, see [Additional resources](#additional-resources).

### Installation

Install the Synthesia plugin:

**Python**:

```shell
uv add "livekit-agents[synthesia]~=1.8"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-synthesia

```

### Authentication

The Synthesia plugin requires a [Synthesia API key](https://docs.synthesia.io/reference/synthesia-api-quickstart#create-your-api-key). Your plan must include interactive avatars.

Set `SYNTHESIA_API_KEY` in your `.env` file.

### Avatar setup

The plugin requires the Interactive ID of at least one avatar that your workspace can access. Only synthetic and personal avatars work as interactive avatars. Stock avatars, such as Ada or Ryan, aren't supported.

To get the ID, open the **Avatars** page in [Synthesia Studio](https://app.synthesia.io/), open the **•••** menu on an avatar, and select **Prepare Interactive ID**.

> ℹ️ **Use the Interactive ID**
> 
> The **Copy ID** option in the same menu returns the ID that Synthesia uses for video generation. The plugin can't use that ID, and passing it raises a `SynthesiaError` with `type=ErrorType.UNKNOWN_AVATAR`.

Pass one to five IDs to `AvatarConfig`. The session renders the first ID. The worker precomputes the other IDs so that you can swap to them later. An ID that your workspace can't access raises a `SynthesiaError` with `type=ErrorType.UNKNOWN_AVATAR`.

In Python, an empty list, more than five IDs, or a single string raises a `ValueError`. In Node.js, pass the IDs as `avatarIds`. A value that isn't an array throws a `TypeError`, and an empty array or more than five IDs throws a `RangeError`.

### Usage

Use the Synthesia plugin in an `AgentSession`. For example, you can use this avatar in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

**Python**:

```python
from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import synthesia

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = synthesia.AvatarSession(
        synthesia.AvatarConfig(
            # IDs of the Synthesia avatars to use. See "Avatar setup" for details.
            avatar_ids=[
                "03cee7ec-ac90-45ec-8c20-74a399cf3dc4",
                "2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77",
            ],
        ),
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
import * as synthesia from '@livekit/agents-plugin-synthesia';

const session = new voice.AgentSession({
  // ... stt, llm, tts, etc.
});

const avatar = new synthesia.AvatarSession(
  new synthesia.AvatarConfig({
    // IDs of the Synthesia avatars to use. See "Avatar setup" for details.
    avatarIds: [
      '03cee7ec-ac90-45ec-8c20-74a399cf3dc4',
      '2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77',
    ],
  }),
);

// Start the avatar and wait for it to join
await avatar.start(session, ctx.room);

// Start your agent session with the user
await session.start({
  // ... room, agent, etc.
});

```

Preview the avatar in the [Agent Console](https://docs.livekit.io/agents/start/console.md) or a frontend [starter app](https://docs.livekit.io/agents/start/frontend.md#starter-apps) that you build.

### Swapping avatars

Call `swap_avatar` (Python) or `swapAvatar` (Node.js) on a started session to change the avatar without an interruption to the conversation. The ID must be one of the IDs that you passed to `AvatarConfig`, because the worker precomputes only those IDs. Pass `"default"` to return to the first ID in the list. The method returns the active avatar ID. To change how long the method waits for the swap, set the `timeout` parameter. In Python, `timeout` is a keyword argument in seconds and defaults to 15. In Node.js, pass `timeout` in an options object as the second argument. The Node.js timeout is in milliseconds and defaults to `15000`.

**Python**:

```python
await avatar.swap_avatar("2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77")
await avatar.swap_avatar("default")  # back to the first ID
await avatar.swap_avatar("2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77", timeout=5.0)  # wait up to 5 seconds

```

---

**Node.js**:

```typescript
await avatar.swapAvatar('2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77');
await avatar.swapAvatar('default'); // back to the first ID
await avatar.swapAvatar('2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77', { timeout: 5000 }); // wait up to 5 seconds

```

### Parameters

This section describes some of the available parameters. For a complete list, see the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/synthesia/index.html#livekit.plugins.synthesia.AvatarSession) or [Node.js](https://docs.livekit.io/reference/agents-js/modules/plugins_agents_plugin_synthesia.html).

- **`avatar_config`** _(AvatarConfig)_: The avatars to load for the session. Build the config with `avatar_ids`, a list of one to five Interactive IDs. In Node.js, pass an `AvatarConfig` built with `avatarIds` as the first constructor argument. For details, see [Avatar setup](#avatar-setup).

- **`api_key`** _(string)_ (optional) - Environment: `SYNTHESIA_API_KEY`: Synthesia workspace API key. The Node.js parameter is `apiKey`.

- **`api_url`** _(string)_ (optional) - Default: `https://developers.synthesia.io` - Environment: `SYNTHESIA_API_URL`: Base URL of the Synthesia API. The Node.js parameter is `apiUrl`.

- **`join_timeout`** _(float)_ (optional) - Default: `30.0`: How long to wait, in seconds, for the avatar to join the room before raising a `SynthesiaError` with `type=ErrorType.TIMEOUT`. The Node.js parameter is `joinTimeout`, a `number` of milliseconds that defaults to `30000`.

- **`avatar_participant_identity`** _(string)_ (optional) - Default: `synthesia-avatar-agent`: The identity of the participant to use for the avatar. To run more than one avatar in the same room, give each avatar a different identity. LiveKit removes the first participant when a second participant joins with the same identity. The Node.js parameter is `avatarParticipantIdentity`.

- **`avatar_participant_name`** _(string)_ (optional) - Default: `Synthesia avatar`: The name of the participant to use for the avatar. The Node.js parameter is `avatarParticipantName`.

## Error handling

Errors from the Synthesia API and the avatar session raise a `SynthesiaError`, a subclass of `APIError`. Use the `type` attribute to tell an invalid API key from an exhausted quota or a plan without interactive avatars. Some errors have no `type`, including a missing API key and a swap that the worker rejects. Use the `retryable` attribute to decide if you can try the same call again.

**Python**:

```python
try:
    await avatar.start(session, room=ctx.room)
except synthesia.SynthesiaError as e:
    if e.type in (
        synthesia.ErrorType.QUOTA_EXCEEDED,
        synthesia.ErrorType.FEATURE_NOT_IN_PLAN,
    ):
        ...  # fall back to an audio-only session
    raise

```

---

**Node.js**:

```typescript
try {
  await avatar.start(session, ctx.room);
} catch (e) {
  if (
    e instanceof synthesia.SynthesiaError &&
    (e.type === synthesia.ErrorType.QUOTA_EXCEEDED ||
      e.type === synthesia.ErrorType.FEATURE_NOT_IN_PLAN)
  ) {
    // fall back to an audio-only session
  }
  throw e;
}

```

## Additional resources

The following resources provide more information about using Synthesia with LiveKit Agents.

- **[Synthesia docs](https://docs.synthesia.io/)**: Synthesia's full documentation site.

- **[Agent Console](https://docs.livekit.io/agents/start/console.md)**: A virtual workbench to test your avatar agent.

- **[Frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps)**: Ready-to-use frontend apps with avatar support.

---

This document was rendered at 2026-12-24T14:31:37.128Z.
For the latest version of this document, see [https://docs.livekit.io/agents/models/avatar/plugins/synthesia.md](https://docs.livekit.io/agents/models/avatar/plugins/synthesia.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).