
## Zoom AI decision model

Available in:
- [x] Node.js
- [x] Python

## Overview

This plugin allows you to use [Zoom Decisions](https://developers.zoom.us/docs/ai-services/decisions/) as a [decision model](https://docs.livekit.io/agents/models/decision.md) for your agents. Zoom Decisions answers all of your questions in one request.

### Installation

Install the plugin:

**Python**:

```shell
uv add "livekit-agents[zoom-ai]~=1.9.1"

```

---

**Node.js**:

```shell
pnpm add @livekit/agents-plugin-zoom@1.x

```

### Authentication

The Zoom AI plugin requires a Zoom AI Services API key with permission to use Decisions. To create a key, see [Get credentials](https://developers.zoom.us/docs/ai-services/auth/) in the Zoom documentation.

Set `ZOOM_AI_API_KEY` in your `.env` file.

### Usage

Create a `DecisionModel` object and call `evaluate()` with the conversation and the questions to ask. Each question is a decision object, such as `llm.Probability`, under a name that you choose. The answers come back under the same names. For question types, answers, and how to ask questions during a session, see [Decisions](https://docs.livekit.io/agents/logic/decisions.md).

**Python**:

```python
from livekit.agents import llm
from livekit.plugins import zoom_ai

decision_model = zoom_ai.DecisionModel(model="zoom-decisions")

response = await decision_model.evaluate(
    input="user: I've been on hold for twenty minutes. Let me talk to a person.",
    decisions={
        "handoff": llm.Probability("The caller asks to speak with a person."),
        "frustration": llm.Score(
            "How frustrated is the caller?",
            levels=["Calm", "Annoyed", "Angry"],
        ),
    },
)

```

---

**Node.js**:

```typescript
import { llm } from '@livekit/agents';
import * as zoom from '@livekit/agents-plugin-zoom';

const decisionModel = new zoom.DecisionModel({ model: 'zoom-decisions' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

```

### Parameters

This section describes some of the available parameters. See the plugin reference for [Python](https://docs.livekit.io/reference/python/livekit/plugins/zoom_ai/index.html#livekit.plugins.zoom_ai.DecisionModel) or [Node.js](https://docs.livekit.io/reference/agents-js/classes/plugins_agents_plugin_zoom.DecisionModel.html) for a complete list of all available parameters.

- **`model`** _(str)_ (optional) - Default: `zoom-decisions`: The Zoom Decisions model to use. For supported IDs, see [Models](#models).

- **`api_key`** _(str)_ (optional): Zoom AI Services API key. Defaults to the `ZOOM_AI_API_KEY` environment variable.

In Node.js this parameter is called `apiKey`.

### Models

The plugin uses `zoom-decisions` by default. To use another model, set the `model` parameter:

| Model ID | Description |
| --- | --- |
| `zoom-decisions` | The default. Optimized for latency and cost. |
| `zoom-decisions-pro` | Optimized for accuracy and complex questions. |

The plugin doesn't support the `zoom-guardrails` model, because that model doesn't accept questions.

## Result details

Each answer is in the `results` field of the response, under the name that you gave the question. Its `value` field holds the answer.

For choice and score questions, the answer can also have a `provider_data["confidence"]` value (`providerData.confidence` in Node.js).

The model can decline to answer a question. The plugin then puts an error message for that question in the `errors` field of the response, and the other questions still get answers.

To learn how to read answers and handle questions that fail, see [Results and errors](https://docs.livekit.io/agents/logic/decisions.md#results).

## Additional resources

The following resources provide more information about using Zoom AI with LiveKit Agents.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Compare the decision models available in LiveKit Inference and through plugins.

- **[Decisions](https://docs.livekit.io/agents/logic/decisions.md)**: Ask questions about the conversation and act on the answers.

- **[Guardrails](https://docs.livekit.io/agents/logic/decisions.md#guardrails)**: Ask your questions in every turn, and block or change the agent's reply based on the answers.

---

#### Virtual avatar

---

## Virtual avatar models overview

## Overview

Virtual avatars add lifelike video output for your voice AI agents. You can integrate a variety of providers to LiveKit Agents with just a few lines of code.

### Plugins

The following plugins are available. Choose a plugin from this list for a step-by-step guide:

| Provider | Python | Node.js |
| -------- | ------ | ------- |
| [Anam](https://docs.livekit.io/agents/models/avatar/plugins/anam.md) | ✓ | ✓ |
| [Avatario](https://docs.livekit.io/agents/models/avatar/plugins/avatario.md) | ✓ | — |
| [AvatarTalk](https://docs.livekit.io/agents/models/avatar/plugins/avatartalk.md) | ✓ | — |
| [Beyond Presence](https://docs.livekit.io/agents/models/avatar/plugins/bey.md) | ✓ | ✓ |
| [bitHuman](https://docs.livekit.io/agents/models/avatar/plugins/bithuman.md) | ✓ | — |
| [D-ID](https://docs.livekit.io/agents/models/avatar/plugins/did.md) | ✓ | ✓ |
| [Keyframe](https://docs.livekit.io/agents/models/avatar/plugins/keyframe.md) | ✓ | — |
| [LemonSlice](https://docs.livekit.io/agents/models/avatar/plugins/lemonslice.md) | ✓ | ✓ |
| [LiveAvatar](https://docs.livekit.io/agents/models/avatar/plugins/liveavatar.md) | ✓ | — |
| [Protoface](https://docs.livekit.io/agents/models/avatar/plugins/protoface.md) | ✓ | ✓ |
| [Runway](https://docs.livekit.io/agents/models/avatar/plugins/runway.md) | ✓ | ✓ |
| [Simli](https://docs.livekit.io/agents/models/avatar/plugins/simli.md) | ✓ | — |
| [Spatius](https://docs.livekit.io/agents/models/avatar/plugins/spatius.md) | ✓ | — |
| [Synthesia](https://docs.livekit.io/agents/models/avatar/plugins/synthesia.md) | ✓ | ✓ |
| [Tavus](https://docs.livekit.io/agents/models/avatar/plugins/tavus.md) | ✓ | ✓ |
| [TruGen](https://docs.livekit.io/agents/models/avatar/plugins/trugen.md) | ✓ | ✓ |

Have another provider in mind? LiveKit is open source and welcomes [new plugin contributions](https://docs.livekit.io/agents/models/contributing.md).

## Usage

The virtual avatar plugins work with the `AgentSession` class automatically. The plugin adds a separate participant, the avatar worker, to the room. The agent session sends its audio output to the avatar worker instead of to the room, which the avatar worker uses to publish synchronized audio + video tracks to the room and the end user.

To add a virtual avatar:

1. Install the selected plugin and API keys
2. Create an `AgentSession`, as in the [voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)
3. Create an `AvatarSession` and configure it as necessary
4. Start the avatar session, passing in the `AgentSession` instance
5. Start the `AgentSession` with audio output disabled (the audio is sent to the avatar session instead)

### Sample code

Here is an example using [Anam](https://docs.livekit.io/agents/models/avatar/plugins/anam.md):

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
         avatarId="...",  # ID of the avatar to use.
      ),
   )

   # Start the avatar
   await avatar.start(session, room=ctx.room)

   # Wait for the avatar to join and publish its video track
   await avatar.wait_for_join()

   # Start your agent session with the user
   await session.start(
      # ... room, agent, room_options, etc....
   )

```

`wait_for_join()` waits until the avatar participant joins the room and publishes its video track. Calling it before `session.start()` ensures the avatar video is live before the agent starts speaking, which avoids a few seconds of audio with no video at the start. By default it waits up to 30 seconds and raises `asyncio.TimeoutError` if the avatar doesn't join in time. Pass `timeout=None` to wait indefinitely.

The avatar participant is removed from the room automatically when the agent job shuts down, so you don't need to clean up the avatar worker yourself.

## Avatar workers

To minimize latency, the avatar provider joins the LiveKit room directly as a secondary participant to publish synchronized audio and video to the room. In your frontend app, you must distinguish between the agent — your Python program running the `AgentSession` — and the avatar worker.

```mermaid
graph LR
User[User] --"User Audio"--> Agent[Agent]
Agent -."Audio Data".-> Avatar[Avatar Worker]
Avatar --"Agent Video"--> User
Avatar --"Agent Audio"--> User
```

You can identify an avatar worker as a participant of kind `agent` with the attribute `lk.publish_on_behalf`. Check for these values in your frontend code to associate the worker's audio and video tracks with the agent.

```typescript
const agent = room.remoteParticipants.find(
  p => p.kind === Kind.Agent && p.attributes['lk.publish_on_behalf'] === null
);
const avatarWorker = room.remoteParticipants.find(
  p => p.kind === Kind.Agent && p.attributes['lk.publish_on_behalf'] === agent.identity
);

```

In React apps, use the [useVoiceAssistant hook](https://docs.livekit.io/reference/components/react/hook/usevoiceassistant.md) to get the correct audio and video tracks automatically:

```typescript
const {
  agent, // The agent participant
  audioTrack, // the worker's audio track
  videoTrack, // the worker's video track
} = useVoiceAssistant();

```

### Custom avatar workers

Available in:
- [ ] Node.js
- [x] Python

> ℹ️ **Note**
> 
> This section is for developers building their own remote avatar workers, typically using the [`AvatarRunner`](https://docs.livekit.io/reference/python/livekit/agents/voice/avatar/#livekit.agents.voice.avatar.AvatarRunner) helper. To use one of the supported avatar providers instead, see [Plugins](#plugins).

A custom avatar worker can call the `lk.playback_started` RPC to signal the agent session that audio playback has actually started on the worker.

Opt in by setting `wait_playback_start=True` on [`DataStreamAudioOutput`](https://docs.livekit.io/reference/python/livekit/agents/voice/avatar/#livekit.agents.voice.avatar.DataStreamAudioOutput):

- `False` (default): `on_playback_started` fires on the first captured frame. Timing is approximate.
- `True`: `on_playback_started` is deferred until the worker sends `lk.playback_started`. Timing reflects when audio actually started playing.

```python
from livekit.agents.voice.avatar import DataStreamAudioOutput

AVATAR_IDENTITY = "avatar_worker"

session.output.audio = DataStreamAudioOutput(
    ctx.room,
    destination_identity=AVATAR_IDENTITY,
    wait_playback_start=True,
)

```

If your worker uses `AvatarRunner`, the RPC is sent automatically the first time it forwards an audio frame. For workers that don't use `AvatarRunner`, call `notify_playback_started()` on your `DataStreamAudioReceiver` instance when playback begins.

## Avatar metrics

All avatar plugins automatically emit `AvatarMetrics` through the avatar session's `metrics_collected` event. You don't need to add any per-plugin code. These metrics report two latencies for monitoring avatar performance:

- **Join latency**: Time from the avatar session starting to the avatar participant joining the room and publishing its video track.
- **Playback latency**: Delay between the agent forwarding the first audio frame and playback starting on the avatar. A high value means the avatar is slow to begin playing the agent's audio.

For field definitions and a subscription example, see [`AvatarMetrics`](https://docs.livekit.io/testing/observability/data.md#avatarmetrics).

## Frontend starter apps

The following [frontend starter apps](https://docs.livekit.io/agents/start/frontend.md#starter-apps) include out-of-the-box support for virtual avatars.

- **[SwiftUI Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/swiftui.md)**: A native iOS, macOS, and visionOS voice AI assistant built in SwiftUI.

- **[Next.js Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/react.md)**: A web voice AI assistant built with React and Next.js.

- **[Flutter Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/flutter.md)**: A cross-platform voice AI assistant app built with Flutter.

- **[React Native Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/react-native.md)**: A native voice AI assistant app built with React Native and Expo.

- **[Android Voice Agent](https://docs.livekit.io/frontends/start/starter-apps/android.md)**: A native Android voice AI assistant app built with Kotlin and Jetpack Compose.

- **[Agent Console](https://docs.livekit.io/testing/agent-console.md)**: A virtual workbench to test your multimodal AI agent.

## Additional resources

- **[Web and mobile frontends](https://docs.livekit.io/agents/start/frontend.md)**: Guide to adding web or mobile frontends to your agent.

- **[Vision](https://docs.livekit.io/agents/multimodality/vision.md)**: Give your agent the ability to see you, too.
