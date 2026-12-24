# LiveKit docs

> LiveKit is an open-source platform for building voice, video, and physical AI agents. It includes the Agents framework for Python and Node.js, realtime WebRTC infrastructure with SDKs for every platform, telephony, and LiveKit Cloud, the hosted commercial offering.

## Overview

LiveKit is an open-source platform for building voice, video, and physical AI agents, built on realtime WebRTC infrastructure. It consists of these primary components:

- **LiveKit Agents framework**: Build AI agents in [Python](https://github.com/livekit/agents) or [Node.js](https://github.com/livekit/agents-js), with [LiveKit Inference](https://docs.livekit.io/agents/models.md#inference) and [plugins](https://docs.livekit.io/agents/models.md#plugins) for STT, LLM, TTS, and realtime models, and [deployment](https://docs.livekit.io/deploy/agents.md) to LiveKit Cloud.
- **Agent frontends**: [Web and mobile UIs](https://docs.livekit.io/frontends.md) for talking to agents, including the Agents UI component library.
- **Telephony**: [SIP integration](https://docs.livekit.io/telephony.md) for inbound and outbound phone calls.
- **LiveKit server**: An open-source WebRTC SFU that routes realtime media and data. Run it on [LiveKit Cloud](https://docs.livekit.io/intro/cloud.md) or [self-host](https://docs.livekit.io/transport/self-hosting.md).
- **Realtime SDKs**: Client and server SDKs for web, Swift, Android, Flutter, React Native, Unity, Python, Node.js, Rust, C++, ESP32, and more. See [LiveKit SDKs](https://docs.livekit.io/reference.md#livekit-sdks).
- **Egress and Ingress**: [Recording and streaming](https://docs.livekit.io/transport/media/ingress-egress/egress.md) out of rooms, and [ingesting](https://docs.livekit.io/transport/media/ingress-egress/ingress.md) external media into them.

How it fits together: every client, agent, and phone call joins a room as a participant and publishes or subscribes to audio, video, and data tracks. Frontends connect with an access token. An agent server runs your agent code and is dispatched into rooms as they need an agent. Telephony bridges phone calls into rooms as SIP participants.

For greater detail, see [Intro to LiveKit](https://docs.livekit.io/intro/overview.md).

## Introduction

### Get Started

---

## LiveKit Documentation

## Get started

Start building with LiveKit.

- **[Agent Builder](https://docs.livekit.io/agents/start/builder.md)**: Create your first agent right in your browser.

- **[Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md)**: Build a voice agent in code with this step-by-step guide.

- **[Coding agent support](https://docs.livekit.io/intro/coding-agents.md)**: Turn your favorite coding agent into a LiveKit expert with skills, docs, and tools.

- **[Understanding LiveKit](https://docs.livekit.io/intro/about.md)**: Dive into concepts and overview of how LiveKit works.

- **[LiveKit reference](https://docs.livekit.io/reference.md)**: Reference docs for LiveKit SDKs and APIs.

## End-to-end platform

Tooling and guides no matter where you are in the development lifecycle.

- **[Build](https://docs.livekit.io/agents.md)**: Realtime framework for production-grade multimodal and voice AI agents.

- **[Integrate](https://docs.livekit.io/agents/models.md)**: Connect your agent to models, systems, and third-party services.

- **[Deploy](https://docs.livekit.io/deploy/agents.md)**: Deploy and scale your agent in production.

- **[Observe](https://docs.livekit.io/testing/observability.md)**: Monitor your agent's behavior for quality and reliability.

## Common use-cases

Explore common agent use-case examples and recipes.

- **[Customer service agents](https://docs.livekit.io/reference/recipes.md?tag=workflows)**: Try out typical agent workflows like call center and medical triage assistants.

- **[Telephony implementations](https://docs.livekit.io/reference/recipes.md?tag=telephony)**: Build agent-powered calling systems.

- **[RAG integrations](https://docs.livekit.io/reference/recipes.md?tag=rag)**: Create chatbots with access to knowledge bases.

- **[Vision agents](https://docs.livekit.io/reference/recipes.md?tag=vision)**: Create AI assistants that process video input.

## SDKs and tools

Explore the full suite of LiveKit SDKs and tools.

**Agent Framework**

- [Python](https://github.com/livekit/agents)
- [Node.js](https://github.com/livekit/agents-js)

**Tools**

- [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md)
- [Agent builder](https://docs.livekit.io/agents/start/builder.md)

**Component Libraries**

- [React](https://github.com/livekit/components-js)
- [Android](https://github.com/livekit/components-android)
- [Swift](https://github.com/livekit/components-swift)
- [Flutter](https://github.com/livekit/components-flutter)

**LiveKit SDKs**

- [JavaScript](https://github.com/livekit/client-sdk-js)
- [Swift](https://github.com/livekit/client-sdk-swift)
- [Android](https://github.com/livekit/client-sdk-android)
- [Flutter](https://github.com/livekit/client-sdk-flutter)

**Server SDKs**

- [Go](https://github.com/livekit/server-sdk-go)
- [Node.js](https://github.com/livekit/node-sdks)
- [Python](https://github.com/livekit/python-sdks)
- [Ruby](https://github.com/livekit/server-sdk-ruby)
