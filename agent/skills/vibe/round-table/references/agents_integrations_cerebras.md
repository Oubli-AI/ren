LiveKit docs › Build Agents › Partner spotlight › Cerebras

---

# Cerebras and LiveKit

> Build voice AI on the world's fastest inference.

- **[Try Cerebras AI](https://cerebras.vercel.app/)**: Experience Cerebras's fast inference in a LiveKit-powered voice AI playground

## Cerebras ecosystem support

[Cerebras](https://cerebras.ai/) provides high-throughput, low-latency AI inference for open models like Qwen and GPT-OSS. Cerebras is an LLM provider and LiveKit Agents provides full support for Cerebras inference via a dedicated plugin with built-in payload optimization. Some Cerebras models are also available in LiveKit Inference, with billing and integration handled automatically.

## Getting started

Use the Voice AI quickstart to build a voice AI app with Cerebras. Select an STT-LLM-TTS pipeline model type and add the following components to build on Cerebras.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Build your first voice AI app with Cerebras.

Install the Cerebras plugin:

```shell
uv add "livekit-agents[cerebras]~=1.8.2"

```

Add your Cerebras API key to your `.env` file:

** Filename: `.env`**

```shell
CEREBRAS_API_KEY=<your-cerebras-api-key>

```

Use the Cerebras LLM to initialize your `AgentSession`:

** Filename: `agent.py`**

```python
from livekit.plugins import cerebras

# ...

# in your entrypoint function
session = AgentSession(
    llm=cerebras.LLM(
        model="llama-3.3-70b",
    ),
)

```

For a full list of supported models, see the [Cerebras docs](https://inference-docs.cerebras.ai/introduction).

## LiveKit Agents overview

LiveKit Agents is an open source framework for building realtime AI apps in Python and Node.js. It supports complex voice AI [workflows](https://docs.livekit.io/agents/logic/workflows.md) with multiple agents and discrete processing steps, and includes built-in load balancing.

LiveKit provides SIP support for [telephony integration](https://docs.livekit.io/agents/start/telephony.md) and full-featured [frontend SDKs](https://docs.livekit.io/agents/start/frontend.md) in multiple languages. It uses [WebRTC](https://docs.livekit.io/intro.md#what-is-webrtc) transport for end-user devices, enabling high-quality, low-latency realtime experiences. To learn more, see [LiveKit Agents](https://docs.livekit.io/agents.md).

## Cerebras integration guide

More information about using Cerebras with LiveKit Agents is available in the following guide:

- **[Cerebras LLM plugin](https://docs.livekit.io/agents/models/llm/cerebras.md)**: Cerebras LLM plugin for LiveKit Agents.

---

This document was rendered at 2026-12-24T14:31:34.881Z.
For the latest version of this document, see [https://docs.livekit.io/agents/integrations/cerebras.md](https://docs.livekit.io/agents/integrations/cerebras.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).