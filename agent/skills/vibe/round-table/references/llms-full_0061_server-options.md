
## Server options

## Options

The constructor for `AgentServer` includes some parameters for configuring the agent server. The following includes some of the available parameters. For the complete list, see the [AgentServer reference](https://docs.livekit.io/reference/python/livekit/agents/index.html#livekit.agents.AgentServer).

> ℹ️ **Python and Node.js differences**
> 
> In Python, the `@server.rtc_session()` decorator is used to define some options for the agent server. In Node.js, these options are set up using the `ServerOptions` class.

> 💡 **Use the quickstart first**
> 
> You can edit the agent created in the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md) to try out the code samples in this topic.

**Python**:

```python
server = AgentServer(
    # Whether the agent can subscribe to tracks, publish data, update metadata, etc.
    permissions,
    # Amount of time to wait for existing jobs to finish when SIGTERM or SIGINT is received
    drain_timeout,
    # The maximum value of load_fnc, above which no new processes will spawn
    load_threshold,
    # A function to perform any necessary initialization before the job starts.
    setup_fnc,
    # Function to determine the current load of the worker. Should return a value between 0 and 1.
    load_fnc,
    # The log level for the agent server and its job processes. Defaults to 'info'.
    log_level,
)

# start the agent server
cli.run_app(server)

```

While `AgentServer` supports the `setup_fnc` and `load_fnc` properties, LiveKit recommends assigning them directly on the `AgentServer` instance:

```python
server.setup_fnc = my_prewarm_function

```

Using setters avoids having to define initialization logic as part of the constructor and makes the server configuration easier to read and compose.

See the [Prewarm function](#prewarm) section for a complete example.

---

**Node.js**:

```ts
const opts = new ServerOptions({
  // path to the agent module, which must export a default Agent object (usually the current file)
  agent: fileURLToPath(import.meta.url),
  // the agent name, used for explicit dispatch
  agentName: 'my-agent',
  // inspect the request and decide if the current agent server should handle it.
  requestFunc,
  // whether the agent can subscribe to tracks, publish data, update metadata, etc.
  permissions,
  // milliseconds to wait for existing jobs to finish when SIGTERM or SIGINT is received
  drainTimeout,
  // the type of agent server to create, either JT_ROOM or JT_PUBLISHER. Defaults to JT_ROOM.
  serverType: JobType.JT_ROOM,
  // a function that reports the current load of the agent server. returns a value between 0-1.
  loadFunc,
  // the maximum value of loadFunc, above which agent server is marked as unavailable.
  loadThreshold,
  // the log level for the agent server and its job processes. defaults to 'info'.
  logLevel: 'info',
})

// start the agent server
cli.runApp(opts);

```

> 🔥 **Caution**
> 
> For security purposes, set the LiveKit API key and secret as environment variables rather than as `ServerOptions` parameters.

### Entrypoint function

The entrypoint function is the main function called for each new job, and is the core of your agent app. To learn more, see the [entrypoint documentation](https://docs.livekit.io/agents/server/job.md#entrypoint) in the job lifecycle topic.

**Python**:

In Python, the entrypoint function is defined using the `@server.rtc_session()` decorator on the agent function:

```python
@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # connect to the room

    # handle the session
    ...

```

---

**Node.js**:

In Node.js, the entrypoint function is defined as a property of the default export of the agent file:

```ts
export default defineAgent({
  entry: async (ctx: JobContext) => {
    // connect to the room
    await ctx.connect();
    // handle the session
  },
});

```

### Request handler

The `on_request` function runs each time the server has a job for the agent. The framework expects agent servers to explicitly accept or reject each job request. If the agent server accepts the request, your [entrypoint function](#entrypoint) is called. If the request is rejected, it's sent to the next available agent server. A rejection indicates that the agent server is unable to handle the job, not that the job itself is invalid. The framework simply reassigns it to another agent server.

If `on_request` is not defined, the default behavior is to automatically accept all requests dispatched to the agent server.

**Python**:

```python
async def request_fnc(req: JobRequest):
    # accept the job request
    await req.accept(
        # the agent's name (Participant.name), defaults to ""
        name="agent",
        # the agent's identity (Participant.identity), defaults to "agent-<jobid>"
        identity="identity",
        # attributes to set on the agent participant upon join
        attributes={"myagent": "rocks"},
    )

    # or reject it
    # await req.reject()

server = AgentServer()

@server.rtc_session(agent_name="my-agent", on_request=request_fnc)
async def my_agent(ctx: JobContext):
    # set up entrypoint function
    # handle the session
    ...

```

---

**Node.js**:

```ts
const requestFunc = async (req: JobRequest) => {
  // accept the job request
  await req.accept(
    // the agent's name (Participant.name), defaults to ""
    'my-agent',
    // the agent's identity (Participant.identity), defaults to "agent-<jobid>"
    'identity',
  );
};

const opts = new ServerOptions({
  requestFunc,
});

```

The `name` parameter is the agent's display name (`Participant.name`), used to identify the agent in the room. It defaults to the agent's identity, and is separate from the agent's [dispatch name](https://docs.livekit.io/agents/server/agent-dispatch.md#dispatch-name) used for explicit dispatch.

### Prewarm function

For isolation and performance reasons, the framework runs each agent job in its own process. Agents often need access to model files that take time to load. To address this, you can use a `prewarm` function to warm up the process before assigning any jobs to it. You can control the number of processes to keep warm using the `num_idle_processes` parameter.

In production, the default number of idle processes is based on the available CPU count:

- **Python**: `math.ceil(cpu_count)`
- **Node.js**: `Math.min(os.availableParallelism(), 4)`

Both SDKs read cgroup CPU limits when computing these defaults, so containers with limited CPU allocations pre-warm fewer processes than the host machine has cores. The Node.js default caps at 4 to limit memory from pre-warmed child processes on large machines. In development mode, both SDKs default to 0 (no pre-warming).

**Python**:

In Python, set the `setup_fnc` for `AgentServer` to your prewarm function:

```python
server = AgentServer()

def prewarm(proc: JobProcess):
    # load silero weights and store to process userdata
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # access the loaded silero instance
    vad: silero.VAD = ctx.proc.userdata["vad"]


```

---

**Node.js**:

In Node.js, the prewarm function is defined as a property of the default export of the agent file:

```ts
export default defineAgent({
  prewarm: async (proc: JobProcess) => {
    // load silero weights and store to process userdata
    proc.userData.vad = await silero.VAD.load();
  },
  entry: async (ctx: JobContext) => {
    // access the loaded silero instance
    const vad = ctx.proc.userData.vad! as silero.VAD;
  },
});

```

> ℹ️ **The default pipeline doesn't need prewarming**
> 
> `AgentSession` provisions a bundled [Silero VAD](https://docs.livekit.io/agents/logic/turns/vad.md) automatically, so the default voice pipeline needs no prewarming. Use `prewarm` for models or other assets you load yourself that are slow to initialize. To control how the bundled local models load, see [Local model preloading](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-preload).

### Model prewarming

Separate from the prewarm function, `AgentSession` opens provider connections for its models ahead of time. Each time an agent starts, including after a handoff, the session calls `prewarm()` on the agent's LLM, STT, and TTS. The first reply then skips the connection handshake. In Node.js, the session also prewarms the models when an agent resumes. You don't need to call `prewarm()` yourself.

Each provider plugin defines what prewarming does. The base STT and TTS classes implement `prewarm()` as a method that does nothing. Providers without a persistent connection don't override it. If you build a custom STT or TTS that holds a persistent connection, override `prewarm()` to open that connection in the background without blocking.

### Agent server load

In [custom deployments](https://docs.livekit.io/deploy/custom/deployments.md), you can configure the conditions under which the agent server stops accepting new jobs through the `load_fnc` and `load_threshold` parameters.

- `load_fnc`: A function that returns the current load of the agent server as a float between 0 and 1.0.
- `load_threshold`: The maximum load value at which the agent server still accepts new jobs.

The default `load_fnc` is the agent server's average CPU utilization over a 5-second window. The default `load_threshold` is `0.7`.

**Python**:

The following example shows how to define a custom load function that limits the agent server to 9 concurrent jobs, independent of CPU usage:

```python
from livekit.agents import AgentServer

server = AgentServer(
    load_threshold=0.9,
)

def compute_load(agent_server: AgentServer) -> float:
    return min(len(agent_server.active_jobs) / 10, 1.0)

server.load_fnc=compute_load

```

---

**Node.js**:

```ts
import { type AgentServer, ServerOptions } from '@livekit/agents';

const computeLoad = (server: AgentServer): Promise<number> => {
  return Math.min(server.activeJobs.length / 10, 1.0);
};

const opts = new ServerOptions({
  agent: fileURLToPath(import.meta.url),
  loadFunc: computeLoad,
  loadThreshold: 0.9,
});

```

> ℹ️ **Not available in LiveKit Cloud**
> 
> The `load_fnc` and `load_threshold` parameters cannot be changed in LiveKit Cloud deployments.

### Health check endpoint

The agent server automatically runs a local HTTP server that serves as a health check endpoint. The health check returns a `200` status when the agent server is connected to LiveKit server and operating normally, or a `503` status if there's a problem (for example, the inference process isn't running or the server isn't connected).

The endpoint is available at the root path (`/`) of the HTTP server. By default, it listens on all network interfaces (`0.0.0.0`) on port `8081` in production mode and a random available port in development mode. No configuration is needed for most deployments.

To customize the host or port, pass the `host` and `port` parameters:

**Python**:

```python
server = AgentServer(
    host="0.0.0.0",  # default: all interfaces
    port=9090,        # default: 8081 in production, random in dev
)

```

---

**Node.js**:

```ts
const opts = new ServerOptions({
  agent: fileURLToPath(import.meta.url),
  host: '0.0.0.0',  // default: all interfaces
  port: 9090,        // default: 8081 in production, random in dev
});

```

> ℹ️ **Health checks in LiveKit Cloud**
> 
> LiveKit Cloud uses this endpoint during [rolling deployments](https://docs.livekit.io/deploy/agents/managing-deployments.md#health-checks) to verify that new agent instances are healthy before routing traffic to them.

### Drain timeout

Agent sessions are stateful and should **not** be terminated abruptly. The Agents framework supports graceful termination: when a `SIGTERM` or `SIGINT` signal is received, the agent server enters a `draining` state. In this state, it stops accepting new jobs but allows existing ones to complete, up to a configured timeout.

The `drain_timeout` (Python) or `drainTimeout` (Node.js) parameter sets the maximum time to wait for active jobs to finish. It defaults to one hour. Python takes the value in seconds and Node.js takes it in milliseconds.

### Permissions

By default, agents can both publish to and subscribe from the other participants in the same room. However, you can customize these permissions by setting the `permissions` parameter. To see the full list of parameters, see the [WorkerPermissions reference](https://docs.livekit.io/reference/python/livekit/agents/index.html#livekit.agents.WorkerPermissions).

**Python**:

```python
server = AgentServer(
    ...
    permissions=WorkerPermissions(
        can_publish=True,
        can_subscribe=True,
        can_publish_data=True,
        # when set to true, the agent won't be visible to others in the room.
        # when hidden, it will also not be able to publish tracks to the room as it won't be visible.
        hidden=False,
    ),
)

```

---

**Node.js**:

```ts
const opts = new ServerOptions({
  agent: fileURLToPath(import.meta.url),
  permissions: {
    canPublish: true,
    canPublishData: true,
    canPublishSources: [],
    canSubscribe: true,
    canUpdateMetadata: true,
    // when set to true, the agent won't be visible to others in the room.
    // when hidden, it will also not be able to publish tracks to the room as it won't be visible
    hidden: false,
  },
});

```

### Agent server type

You can choose to start a new instance of the agent for each room or for each publisher in the room. This can be set when you register your agent server:

**Python**:

In Python, the agent server type can be set using the `type` parameter for the `@server.rtc_session()` decorator:

```python
@server.rtc_session(agent_name="my-agent", type=ServerType.ROOM)
async def my_agent(ctx: JobContext):
    # ...

```

---

**Node.js**:

```ts
const opts = new ServerOptions({
  // path to the agent module, which must export a default Agent object
  agent: fileURLToPath(import.meta.url),
  // when omitted, the default is JobType.JT_ROOM
  serverType: JobType.JT_ROOM,
});

```

The `ServerType` enum has two options:

- `ROOM`: Create a new instance of the agent for each room.
- `PUBLISHER`: Create a new instance of the agent for each publisher in the room.

If the agent is performing resource-intensive operations in a room that could potentially include multiple publishers (for example, processing incoming video from a set of security cameras), you can set `agent server_type` to `JT_PUBLISHER` to ensure that each publisher has its own instance of the agent.

For `PUBLISHER` jobs, call the entrypoint function once for each publisher in the room. The `JobContext.publisher` object contains a `RemoteParticipant` representing that publisher.

## Starting the agent server

To spin up an agent server with the configuration defined in the `AgentServer` constructor, call the CLI:

**Python**:

```python
if __name__ == "__main__":
    cli.run_app(server)

```

---

**Node.js**:

```ts
cli.runApp(opts);

```

The Agents agent server CLI provides two subcommands: `start` and `dev`. The former outputs raw JSON data to stdout, and is recommended for production. `dev` is recommended to use for development, as it outputs human-friendly colored logs, and supports hot reloading on Python.

## Log levels

By default, your agent server and all of its job processes output logs at the `info` level or higher. Configure the log level in any of the following ways:

- Set the `LIVEKIT_LOG_LEVEL` (Python) or `LOG_LEVEL` (Node.js) environment variable.
- Pass `log_level` to `AgentServer` in Python.
- Use the `--log-level` CLI flag when starting the agent server.

The CLI flag takes precedence over the environment variable, which takes precedence over the value set in code.

### Environment variable

Set the environment variable to configure the log level without changing your code or startup command. This is useful for deployment environments where you want to adjust log verbosity without rebuilding your agent. The agent reads the variable when it starts directly, from your terminal or a `Dockerfile`:

**Python**:

```shell
LIVEKIT_LOG_LEVEL=debug uv run src/agent.py start

```

---

**Node.js**:

```shell
LOG_LEVEL=debug node dist/main.js start

```

> ℹ️ **Python log level configuration**
> 
> For Python agents, the `lk agent` commands don't read `LIVEKIT_LOG_LEVEL`. Use the `--log-level` flag with the CLI instead. Node.js agents read `LOG_LEVEL` in both cases.

You can also add it to your `.env.local` file alongside your other LiveKit credentials:

**Python**:

```shell
LIVEKIT_LOG_LEVEL=debug

```

---

**Node.js**:

```shell
LOG_LEVEL=debug

```

### Server options parameter

Available in:
- [ ] Node.js
- [x] Python

Pass `log_level` to `AgentServer` to set the log level in code:

```python
server = AgentServer(
    log_level="debug",
)

```

This applies when you start the agent server directly. The `lk agent` commands set the log level themselves, so use the `--log-level` flag with the CLI.

In Node.js, `cli.runApp` always applies its own log level, so `logLevel` in `ServerOptions` has no effect. Use the environment variable or the CLI flag instead.

### CLI flag

Pass `--log-level` when starting the agent server to override the log level at startup:

```shell
lk agent start --log-level=debug

```

### Available log levels

The following log levels are available:

- `trace`: Very detailed tracing information.
- `debug`: Detailed information for debugging.
- `info`: Default level for general information.
- `warn`: Warning messages.
- `error`: Error messages.
- `critical` (Python) or `fatal` (Node.js): Critical error messages.

## Deployment environment variable

LiveKit Cloud sets the `LIVEKIT_AGENT_DEPLOYMENT` environment variable on every agent's containers, regardless of which [deployment](https://docs.livekit.io/deploy/agents/deployments.md) it runs in. Your worker registers under the right deployment automatically — no code change is required.

The value tells you which deployment the agent is running in:

- **Production**: `LIVEKIT_AGENT_DEPLOYMENT` is set to an **empty string**.
- **Local development**: [`lk agent dev`](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent.md#dev) sets it to a random `dev-` ID. Otherwise, it's unset.
- **Non-production deployment**: `LIVEKIT_AGENT_DEPLOYMENT` is set to the deployment name, for example `staging`.

Use this variable to branch on the current deployment at runtime. To learn more and for example code, see [Branch on deployment name at runtime](https://docs.livekit.io/deploy/agents/deployments.md#env-var).

---

### Models

---

## Models overview

## Overview

Voice agents require one or more AI models to provide understanding, intelligence, and speech. You can choose to use a high-performance STT-LLM-TTS voice pipeline constructed from multiple specialized models, or to use a realtime model with direct speech-to-speech capabilities. For a comparison of these pipeline types and guidance on when to use each one, see [Pipeline types](https://docs.livekit.io/agents/models/pipelines.md).

LiveKit Agents includes support for a wide variety of AI providers, from the largest research companies to emerging startups. You can use LiveKit Inference to access many of these models [directly through LiveKit Cloud](#inference), or you can use the open source [plugins](#plugins) to connect directly to a wider range of model providers.

## LiveKit Inference

LiveKit Inference provides access to many of the best models and providers for voice agents, including STT, LLM, TTS, and realtime models from OpenAI, Google, AssemblyAI, Deepgram, Cartesia, Inworld, and more. LiveKit Inference is included with LiveKit Cloud and doesn't require additional plugins. It's [zero data retention](https://docs.livekit.io/agents/models/inference.md#zero-data-retention) by default, so your prompts, audio, and model outputs are never stored or used to train models.

- **[LiveKit Inference](https://docs.livekit.io/agents/models/inference.md)**: Access STT, LLM, TTS, and realtime models.

## Plugins

LiveKit Agents includes a large ecosystem of open source plugins for a variety of AI providers. Each plugin is designed to support a single provider, but may cover a range of functionality depending on the provider. For instance, the OpenAI plugin includes support for OpenAI language models, speech, transcription, and the GPT-Live and Realtime API speech-to-speech models.

For Python, the plugins are offered as optional dependencies on the base SDK. For instance, to install the SDK with the OpenAI plugin, run the following command:

```shell
uv add "livekit-agents[openai]~=1.8"

```

For Node.js, the plugins are offered as individual packages. For instance, to install the OpenAI plugin, use the following command:

```shell
pnpm add "@livekit/agents-plugin-openai@1.x"

```

Each plugin requires that you have your own account with the provider, as well as an API key or other credentials. You can find authentication instructions in the documentation for each individual plugin.

### OpenAI API compatibility

Many providers have standardized around the OpenAI API format for chat completions and more. Support for a number of these providers is included out-of-the-box with the OpenAI plugin, and you can find specific instructions in the associated documentation. For any provider not included, you can override the API key and base URL at initialization for the LLM, STT, and TTS interfaces in the plugin.

> ❗ **API Mode for OpenAI-Compatible Endpoints**
> 
> When using OpenAI-compatible endpoints (providers with custom `base_url`), confirm you're using the API mode that matches the implementation, as mode choice varies by provider. See [API modes](https://docs.livekit.io/agents/models/llm/openai.md#api-modes) for more information.

**Python**:

```python
from livekit.plugins import openai
import os

session = AgentSession(
   llm=openai.LLM(
      model="model-name", 
      base_url="https://api.provider.com/v1", 
      api_key=os.getenv("PROVIDER_API_KEY")
   ),
    # ... stt, tts, etc ...
)

```

---

**Node.js**:

```typescript
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
   llm: openai.LLM({ 
      model: "model-name", 
      baseURL: "https://api.provider.com/v1", 
      apiKey: process.env.PROVIDER_API_KEY
   }),
   // ... stt, tts, etc ...
});

```

### Contributing

The LiveKit Agents plugin framework is extensible and community-driven. To build a plugin for a new provider, or to tell LiveKit about an upcoming model launch, see [Contributing plugins](https://docs.livekit.io/agents/models/contributing.md).

## Usage

Use models with the `AgentSession` class. This class accepts models in the `stt`, `tts`, and `llm` arguments. For LiveKit Inference models, use the `inference` module classes. For plugin models, use the plugin classes directly.

For instance, a simple `AgentSession` built on LiveKit Inference might look like the following:

**Python**:

```python
from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/flux-general",
        language="en"
    ),
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
    ),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
)

```

---

**Node.js**:

```typescript
import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "deepgram/flux-general",
        language: "en"
    }),
    llm: new inference.LLM({
        model: "google/gemma-4-31b-it",
    }),
    tts: "fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
});

```

To use plugins instead, you can configure it like this:

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins import openai, cartesia, assemblyai

# Use Responses API (recommended for direct OpenAI usage)
session = AgentSession(
    llm=openai.responses.LLM(model="gpt-5.3-chat-latest"),
    tts=cartesia.TTS(model="sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
    stt=assemblyai.STT(language="en"),
)

```

---

**Node.js**:

```typescript
import { AgentSession } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new AgentSession({
    llm: new openai.responses.LLM({ model: "gpt-5.3-chat-latest" }),
    tts: new cartesia.TTS({ model: "sonic-3", voice: "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc" }),
    stt: new assemblyai.STT({ language: "en" }),
});

```

You can use a combination of LiveKit Inference and plugins to build your voice agent. Additionally, you can change models during a session to optimize for different use cases or conversation phases. For more information, see [Workflows](https://docs.livekit.io/agents/logic/workflows.md).

## In this section

The following guides cover all models available in LiveKit Agents, both through LiveKit Inference and additional plugins. Refer to these guides for model availability, configuration options, and usage instructions.

- **[LiveKit Inference](https://docs.livekit.io/agents/models/inference.md)**: Access STT, LLM, TTS, and realtime models.

- **[Large language models (LLM)](https://docs.livekit.io/agents/models/llm.md)**: Chat and reasoning models from the largest research companies and emerging startups.

- **[Speech-to-text (STT)](https://docs.livekit.io/agents/models/stt.md)**: Transcription models from providers including Deepgram and AssemblyAI.

- **[Text-to-speech (TTS)](https://docs.livekit.io/agents/models/tts.md)**: Speech models and custom voices from providers including Cartesia and Fish Audio.

- **[Realtime models](https://docs.livekit.io/agents/models/realtime.md)**: Speech-to-speech models from providers including OpenAI and Google.

- **[Decision models](https://docs.livekit.io/agents/models/decision.md)**: Models that answer questions about a conversation instead of generating text.

- **[Virtual avatars](https://docs.livekit.io/agents/models/avatar.md)**: Realtime video avatars from providers including Anam and Tavus.
