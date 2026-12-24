LiveKit docs › Build Agents › Get Started › Voice AI quickstart

---

# Voice AI quickstart

> Build and deploy a simple voice assistant in less than 10 minutes.

## Overview

This guide walks you through the setup of your very first voice assistant using LiveKit Agents. In less than 10 minutes, you'll have a voice assistant that you can speak to in your terminal, browser, telephone, or native app.

> 💡 **LiveKit Agent Builder**
> 
> The LiveKit Agent Builder is a quick way to get started with voice agents in your browser, without writing any code. It's perfect for prototyping and exploring ideas, but doesn't have as many features as the full LiveKit Agents SDK. See the [Agent Builder](https://docs.livekit.io/agents/start/builder.md) guide for more details.

## Requirements

Before you start, you need:

**Python**:

- The [uv](https://docs.astral.sh/uv/getting-started/installation/) package manager. It installs a supported Python version for you if you don't have one.

---

**Node.js**:

- Node.js >= 24.
- The [pnpm](https://pnpm.io/installation) package manager, version 10 or later.

## Install the LiveKit CLI

The LiveKit CLI creates, runs, and deploys your agent. Install it for your operating system:

**macOS**:

Install the LiveKit CLI with [Homebrew](https://brew.sh/):

```text
brew install livekit-cli

```

---

**Linux**:

```text
curl -sSL https://get.livekit.io/cli | bash

```

> 💡 **Tip**
> 
> You can also download the latest precompiled binaries [here](https://github.com/livekit/livekit-cli/releases/latest).

---

**Windows**:

```text
winget install LiveKit.LiveKitCLI

```

> 💡 **Tip**
> 
> You can also download the latest precompiled binaries [here](https://github.com/livekit/livekit-cli/releases/latest).

---

**From Source**:

This repo uses [Git LFS](https://git-lfs.github.com/) for embedded video resources. Please ensure git-lfs is installed on your machine before proceeding.

```text
git clone github.com/livekit/livekit-cli
make install

```

## Sign in to LiveKit Cloud

Sign in to [LiveKit Cloud](https://cloud.livekit.io/) and link a project to the CLI. If you don't have an account, sign up for free in the browser window that opens:

```shell
lk cloud auth

```

## Set up your coding agent

Install LiveKit's [Agent Skills](https://docs.livekit.io/intro/coding-agents.md#agent-skills) and Docs MCP server for your coding agents, like [Claude Code](https://claude.com/product/claude-code), [Cursor](https://www.cursor.com/), or [Codex](https://openai.com/codex/). They teach your coding agent to build, test, and deploy LiveKit agents:

```shell
lk skills install --global

```

## Create your agent

Create your project from a starter:

**Python**:

```shell
lk agent init my-agent --template agent-starter-python

```

---

**Node.js**:

```shell
lk agent init my-agent --template agent-starter-node

```

The CLI creates the `my-agent` directory from the [Python](https://github.com/livekit-examples/agent-starter-python) or [Node.js](https://github.com/livekit-examples/agent-starter-node) starter project, which includes a complete working agent, simulation scenarios, and an `AGENTS.md` for coding agents. It asks a few questions as it goes:

- **Project.** If you've linked more than one LiveKit Cloud project, confirm the one to use.
- **Dependencies.** Install them.
- **Coding agents.** Choose the coding agents to install the Agent Skills for in this project. A project copy stays with the code for anyone who clones it. Select none to rely on your global install.

## Run your agent

Run your agent in development mode:

```shell
cd my-agent
lk agent dev

```

## Speak to your agent

Talk to your agent in the [Agent Console](https://docs.livekit.io/testing/agent-console.md):

1. Open the Agent Console link that `lk agent dev` prints.
2. Click **Start a session**.
3. Speak into your microphone.

The Console shows your agent's responses in realtime. Its tool panes show events, tool calls, and model timing for each turn.

## Customize your agent

Open the `my-agent` directory in your coding agent and describe the agent you want. The Agent Skills and the project's `AGENTS.md` show it how to build, test, and debug LiveKit agents. To get started, paste one of these prompts. Each one asks your coding agent to check its work: [simulations](https://docs.livekit.io/testing/simulations.md) grade whole conversations, and the [agent debugger](https://docs.livekit.io/testing/debugger.md) shows the tool calls and handoffs behind each reply.

Give your agent a new personality:

```text
Turn this agent into a patient Spanish tutor. Speak mostly in Spanish, and switch to English when I get stuck. Add a simulation scenario that checks it switches languages, and update the existing scenarios to fit the new role.

```

Keep track of state across the conversation:

```text
Make this agent a trivia host. Ask one question at a time, keep score, and get more dramatic as the game goes on. Play a few rounds with the agent debugger to check the score stays right.

```

Give your agent a tool:

```text
Add a tool that looks up the current weather for a city with the Open-Meteo API. Write simulation scenarios for a real city and a made-up one, then try both with the agent debugger.

```

Hand off between agents:

```text
Make this agent take a pizza order. When the order is complete, read it back and hand off to a separate checkout agent that confirms the delivery address. Run a full order through the agent debugger, including a change of mind.

```

After each change, talk to your agent again in the Agent Console to try it out.

## Deploy to LiveKit Cloud

Deploy your agent to LiveKit Cloud so it runs without your computer. From the `my-agent` directory, run:

```shell
lk agent create

```

The CLI asks which region to deploy to, then registers your agent with your LiveKit Cloud project, builds it, and deploys it. To talk to the deployed agent, open your project's [Agents dashboard](https://cloud.livekit.io/projects/p_/agents) and launch the Agent Console. To deploy later changes, run `lk agent deploy`. For more, see the [deployment quickstart](https://docs.livekit.io/deploy/agents/quickstart.md).

## Improve your agent

After people talk to your deployed agent, your coding agent can read those sessions to find and fix problems. Sign in with your user account:

```shell
lk cloud auth

```

Then ask your coding agent to read your recent sessions with `lk analytics` and suggest fixes. To learn more, see [Session data](https://docs.livekit.io/intro/coding-agents.md#session-data).

## Next steps

Follow these guides to bring your voice AI app to life in the real world.

- **[Web and mobile frontends](https://docs.livekit.io/agents/start/frontend.md)**: Put your agent in your pocket with a custom web or mobile app.

- **[Telephony integration](https://docs.livekit.io/agents/start/telephony.md)**: Your agent can place and receive calls with LiveKit's SIP integration.

- **[Testing your agent](https://docs.livekit.io/testing.md)**: Add behavioral tests to fine-tune your agent's behavior.

- **[Building voice agents](https://docs.livekit.io/agents/build.md)**: Comprehensive documentation to build advanced voice AI apps with LiveKit.

- **[Agent server](https://docs.livekit.io/agents/server.md)**: Learn how to manage your agents with agent servers and jobs.

- **[Deploying to LiveKit Cloud](https://docs.livekit.io/agents/ops/deployment.md)**: Learn more about deploying and scaling your agent in production.

- **[AI Models](https://docs.livekit.io/agents/models.md)**: Explore the full list of AI models available with LiveKit Agents.

- **[Recipes](https://docs.livekit.io/reference/recipes.md)**: A comprehensive collection of examples, guides, and recipes for LiveKit Agents.

## Appendix

For reference, here's a complete working version of the quickstart agent. You don't need to copy it: `lk agent init` already created the starter project, which includes this agent plus tests and other extras.

The agent uses an STT-LLM-TTS pipeline through [LiveKit Inference](https://docs.livekit.io/agents/models/inference.md), so you don't need provider API keys. Choose a pipeline to see its models and code. To compare them, see [Pipeline types](https://docs.livekit.io/agents/models/pipelines.md). For more models, see [AI models](https://docs.livekit.io/agents/models.md).

**STT-LLM-TTS pipeline**:

Your agent strings together three specialized models into a voice pipeline.

![Diagram showing STT-LLM-TTS pipeline.](/images/agents/stt-llm-tts-pipeline.svg)

| Component | Model | Alternatives |
| --- | --- | --- |
| STT | AssemblyAI STT 3.7 Realtime Agent | [STT models](https://docs.livekit.io/agents/models/stt.md) |
| LLM | Gemma 4 31B | [LLM models](https://docs.livekit.io/agents/models/llm.md) |
| TTS | Fish Audio S3 Pro | [TTS models](https://docs.livekit.io/agents/models/tts.md) |

** Filename: `agent.py`**

```python
from dotenv import load_dotenv

from livekit import agents
from livekit.agents import AgentServer, AgentSession, Agent, inference, room_io, TurnHandlingOptions
from livekit.plugins import ai_coustics

load_dotenv(".env.local")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a helpful voice AI assistant.
            You eagerly assist users with their questions by providing information from your extensive knowledge.
            Your responses are concise, to the point, and without any complex formatting or punctuation including emojis, asterisks, or other symbols.
            You are curious, friendly, and have a sense of humor.""",
        )

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
        llm=inference.LLM(model="google/gemma-4-31b-it"),
        tts=inference.TTS(
            model="fishaudio/s3-pro",
            voice="fa4c9eb3dccc4806b382b40d61c6b10a",
        ),
        turn_handling=TurnHandlingOptions(
            turn_detection=inference.TurnDetector(),
        ),
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_S),
            ),
        ),
    )

    await session.generate_reply(
        instructions="Greet the user and offer your assistance."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)


```

** Filename: `main.ts`**

```typescript
import {
  type JobContext,
  ServerOptions,
  cli,
  defineAgent,
  inference,
  voice,
} from '@livekit/agents';
import * as aiCoustics from '@livekit/plugins-ai-coustics';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';
import { createAgent } from './agent';

dotenv.config({ path: '.env.local' });

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const session = new voice.AgentSession({
      stt: new inference.STT({ model: 'assemblyai/assemblyai-stt-3-7-realtime-agent' }),
      llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
      tts: new inference.TTS({
        model: 'fishaudio/s3-pro',
        voice: 'fa4c9eb3dccc4806b382b40d61c6b10a',
      }),
      turnHandling: {
        turnDetection: new inference.TurnDetector(),
      },
    });

    await session.start({
      agent: createAgent(),
      room: ctx.room,
      inputOptions: {
        noiseCancellation: aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfS }),
      },
    });

    await ctx.connect();

    const handle = session.generateReply({
      instructions: 'Greet the user and offer your assistance.',
    });
  },
});

cli.runApp(new ServerOptions({ agent: fileURLToPath(import.meta.url), agentName: 'my-agent' }));

```

** Filename: `agent.ts`**

```typescript
import { voice } from '@livekit/agents';

export function createAgent() {
  return voice.Agent.create({
    instructions: `You are a helpful voice AI assistant.
      You eagerly assist users with their questions by providing information from your extensive knowledge.
      Your responses are concise, to the point, and without any complex formatting or punctuation including emojis, asterisks, or other symbols.
      You are curious, friendly, and have a sense of humor.`,
  });
}

```

---

**Realtime model**:

Your agent uses a single realtime model for an expressive, lifelike voice.

![Diagram showing realtime model.](/images/agents/realtime-model.svg)

| Model | Alternatives |
| --- | --- |
| [OpenAI GPT Realtime 2.1](https://docs.livekit.io/agents/models/realtime/openai.md) | [Realtime models](https://docs.livekit.io/agents/models/realtime.md) |

** Filename: `agent.py`**

```python
from dotenv import load_dotenv

from livekit import agents
from livekit.agents import AgentServer, AgentSession, Agent, inference, room_io
from livekit.plugins import ai_coustics

load_dotenv(".env.local")

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice AI assistant.")

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        llm=inference.RealtimeModel(
            model="openai/gpt-realtime-2.1",
            voice="marin",
        )
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_S),
            ),
        ),
    )

    await session.generate_reply(
        instructions="Greet the user and offer your assistance. You should start by speaking in English."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)


```

** Filename: `main.ts`**

```typescript
import {
  type JobContext,
  ServerOptions,
  cli,
  defineAgent,
  inference,
  voice,
} from '@livekit/agents';
import * as aiCoustics from '@livekit/plugins-ai-coustics';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';
import { createAgent } from './agent';

dotenv.config({ path: '.env.local' });

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const session = new voice.AgentSession({
      llm: new inference.RealtimeModel({
        model: 'openai/gpt-realtime-2.1',
        voice: 'marin',
      }),
    });

    await session.start({
      agent: createAgent(),
      room: ctx.room,
      inputOptions: {
        noiseCancellation: aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfS }),
      },
    });

    await ctx.connect();

    await session.generateReply({
      instructions: 'Greet the user and offer your assistance. You should start by speaking in English.',
    });
  },
});

cli.runApp(new ServerOptions({ agent: fileURLToPath(import.meta.url), agentName: 'my-agent' }));

```

** Filename: `agent.ts`**

```typescript
import { voice } from '@livekit/agents';

export function createAgent() {
  return voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
  });
}

```

---

This document was rendered at 2026-12-24T14:31:43.872Z.
For the latest version of this document, see [https://docs.livekit.io/agents/start/voice-ai.md](https://docs.livekit.io/agents/start/voice-ai.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).