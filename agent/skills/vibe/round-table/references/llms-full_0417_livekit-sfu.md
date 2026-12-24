
## LiveKit SFU

## Overview

LiveKit server is an open source WebRTC Selective Forwarding Unit (SFU) that routes media between participants. This topic compares the SFU model to peer-to-peer and Multipoint Conferencing Unit (MCU) architectures, and describes how LiveKit SFU is built.

Each of these architectures moves media, meaning audio and video, from publishers to subscribers. A publisher is a participant that sends media, and a subscriber is a participant that receives it.

## Architecture comparison

A WebRTC app can send media directly between peers, or through a server that either mixes or forwards the streams. The choice determines how much bandwidth each participant uses, how much control your app has over individual tracks, and how far a session can scale.

### Peer-to-peer

Plain WebRTC is a peer-to-peer protocol. When two peers connect, they exchange media directly. This works well for 2–3 peers. Beyond that, each peer has to upload a separate copy of its media to every other peer, and few internet connections can consistently upload five 720p video streams at 1.5 megabits per second each. Scaling WebRTC to groups of more than 2–3 people requires a client-server model.

### Mixing with an MCU

An MCU, also known as a multipoint control unit, is a central server that combines the media from every publisher into a single stream for each subscriber. Each publisher sends its encoded and compressed streams to the MCU. The MCU decompresses and decodes each stream, combines it with the streams from other publishers, and sends one stream to each subscriber. It mixes audio streams together and composites video streams into a predefined layout, like a row or grid of tiles.

An MCU saves bandwidth on both ends. Each publisher sends only one copy of each stream, and each subscriber receives only one composite stream.

The tradeoff is flexibility. Your app can't adjust the volume of an individual audio stream, because the MCU has already mixed it. If your app UI doesn't use a row or grid of videos, you need to either compromise on the interface design or write code that splits the composite video back into individual tiles.

Scale is another limitation. Decoding, compositing, and re-encoding every stream requires a high-capacity server, and a session that grows too large for one server is difficult to split.

### Forwarding with an SFU

LiveKit uses an SFU instead. An SFU is a router optimized for low-latency, high-bandwidth media forwarding. A publisher sends encoded and compressed media to the SFU, and the SFU forwards a copy of each stream to every interested subscriber without decoding or re-encoding the media. In WebRTC, each of these streams is called a track.

As with an MCU, each publisher sends only one copy of its media. An SFU trades downstream bandwidth for flexibility and scalability. A user subscribed to the camera feeds of five other participants receives five individual video streams, instead of the one composite stream an MCU sends.

In exchange, your app isn't tied to how the media server combines streams. You have full control over every individual audio and video track.

In a self-hosted deployment, each room must fit on a single node. [LiveKit Cloud](https://docs.livekit.io/intro/cloud.md) can distribute a room across multiple servers in a global mesh.

LiveKit SFU also adapts tracks to each subscriber automatically. The server estimates the downstream bandwidth for each subscriber and forwards the quality layer, such as a lower resolution or bitrate, that fits within it. In client SDKs that support [adaptive stream](https://docs.livekit.io/transport/media/subscribe.md#adaptive-stream), you can also have the SDK request a resolution that matches the size of the video element and pause video that isn't visible.

## LiveKit SFU architecture

LiveKit server is written in Go and uses [Pion](https://github.com/pion/webrtc), a Go implementation of WebRTC. The SFU is horizontally scalable. You can run it on one node or a hundred nodes with an identical configuration.

A single-node deployment has no external dependencies. A distributed, multi-node deployment requires Redis. Redis records which node hosts each room and relays messages between nodes. This ensures that all clients joining a particular room connect to the same node.

The following diagram shows the LiveKit server architecture:

![LiveKit architecture diagram](/images/diagrams/architecture.svg)

## Additional resources

The following topics explain the concepts the SFU builds on and show you how to run your own LiveKit server.

- **[Rooms, participants, and tracks](https://docs.livekit.io/intro/basics/rooms-participants-tracks.md)**: Learn the core building blocks that the SFU routes media between.

- **[Video simulcast](https://docs.livekit.io/transport/media/advanced.md#video-simulcast)**: Publish multiple quality layers so the server can forward the one that fits each subscriber.

- **[Running LiveKit locally](https://docs.livekit.io/transport/self-hosting/local.md)**: Start a LiveKit server on your machine and connect to it.

- **[Distributed multi-region](https://docs.livekit.io/transport/self-hosting/distributed.md)**: Run LiveKit across multiple nodes and regions with Redis.

- **[Client protocol](https://docs.livekit.io/reference/internals/client-protocol.md)**: Learn how LiveKit communicates with clients, for building SDKs or contributing to LiveKit.

---

## Reference

### Get Started

---

## Overview

## Access control

- **[Access tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md)**: Token structure, grants, and permissions for authenticating with LiveKit.

## Developer tools

- **[LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md)**: Setup, project management, app templates, and agent commands.

- **[Docs MCP server](https://docs.livekit.io/reference/developer-tools/docs-mcp.md)**: Integrate LiveKit documentation into coding agents and IDE assistants.

## Agents framework

- **[Turn handling options](https://docs.livekit.io/reference/agents/turn-handling-options.md)**: Reference for turn detection and turn-handling configuration.

- **[Events and error handling](https://docs.livekit.io/reference/agents/events.md)**: Reference documentation for events and error handling.

- **[Agent dispatch service API](https://docs.livekit.io/reference/agents/agent-dispatch-service-api.md)**: Dispatch named agents to specific rooms.

- **[Inference LLM parameters](https://docs.livekit.io/reference/agents/inference-llm-parameters.md)**: Reference for LLM parameters used with the Agents framework.

## LiveKit Cloud API

- **[LiveKit Cloud API](https://docs.livekit.io/reference/api.md)**: Manage LiveKit Cloud projects, members, API keys, webhooks, simulations, and session data over HTTP.

## LiveKit SDKs

## UI Components

## Server APIs

## Internals

- **[LiveKit SFU](https://docs.livekit.io/reference/internals/livekit-sfu.md)**: Reference documentation for the LiveKit SFU.

- **[Signaling protocol](https://docs.livekit.io/reference/internals/client-protocol.md)**: Reference documentation for the signaling protocol.

## Telephony

- **[SIP participant](https://docs.livekit.io/reference/telephony/sip-participant.md)**: Reference documentation for the SIP participant.

- **[SIP API](https://docs.livekit.io/reference/telephony/sip-api.md)**: Reference documentation for the SIP API.

- **[Phone Numbers API](https://docs.livekit.io/reference/telephony/phone-numbers-api.md)**: Reference documentation for the Phone Numbers API.

- **[SIP handshake](https://docs.livekit.io/reference/telephony/sip-handshake.md)**: Detailed steps in the SIP handshake process.

- **[Codecs negotiation & support](https://docs.livekit.io/reference/telephony/codecs-negotiation.md)**: Learn how audio codecs are negotiated during SIP calls and which codecs LiveKit supports.

- **[Troubleshooting](https://docs.livekit.io/reference/telephony/troubleshooting.md)**: Reference documentation for troubleshooting telephony issues.

## Migration guides

- **[Agents v0.x to v1 migration - Node.js](https://docs.livekit.io/reference/migration-guides/v0-migration/nodejs.md)**: Reference documentation for migrating from v0.x to v1.x Node.js Agents framework.

- **[Agents v0.x to v1 migration - Python](https://docs.livekit.io/reference/migration-guides/v0-migration/python.md)**: Reference documentation for migrating from v0.x to v1.x Python Agents framework.

- **[Agents 1.x to 1.5 migration - Node.js](https://docs.livekit.io/reference/migration-guides/agents-v1.5.md)**: Reference documentation for migrating from Agents 1.x to 1.5 in the Node.js framework.

- **[SDK v1 to v2 migration](https://docs.livekit.io/reference/migration-guides/migrate-from-v1.md)**: Reference documentation for migrating from v1 to v2 SDKs.

- **[LiveKit CLI 2.x to 3.0 migration](https://docs.livekit.io/reference/developer-tools/livekit-cli/migrate-to-v3.md)**: Reference documentation for migrating to LiveKit CLI 3.0.

## Other

- **[Room service API](https://docs.livekit.io/reference/other/roomservice-api.md)**: Reference documentation for the Room service API.

- **[Egress API](https://docs.livekit.io/reference/other/egress/api.md)**: Reference documentation for the Egress API.

- **[Egress examples](https://docs.livekit.io/reference/other/egress/examples.md)**: Egress examples for recording participants, rooms, and tracks.

- **[Ingress API](https://docs.livekit.io/reference/other/ingress/api.md)**: Reference documentation for the Ingress API.
