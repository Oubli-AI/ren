LiveKit docs › Test & Evaluate › Debugging and testing › Agent Console

---

# Agent Console

> Debug your agents in realtime in the browser.

## Overview

The LiveKit Agent Console is a web-based tool that allows you to debug your agents in realtime. It provides a visual interface to monitor events and tool execution, analyze timing and performance of models, and interact with participants and agents. It also provides a way to observe live sessions as a hidden participant, allowing you to see exactly how agents behave live with real users.

The Console is compatible with agents running anywhere, whether deployed to LiveKit Cloud via code or the [Agent Builder](https://docs.livekit.io/agents/start/builder.md), self-hosted, or running locally on your machine.

Access the Agent Console by clicking the **Launch Console** button visible on any agent or in your project's [Agents dashboard](https://cloud.livekit.io/projects/p_/agents).

> ℹ️ **Agent Console and console mode**
> 
> Agent Console runs in the browser and works against any agent, including ones deployed to LiveKit Cloud. To talk to an agent running on your own machine from the terminal instead, use [console mode](https://docs.livekit.io/agents/server/startup-modes.md#console-mode) in the LiveKit CLI. The two are separate tools.

> ❗ **Agents SDK version**
> 
> Agent Console requires the following Agents SDK versions for most functionality:
> 
> - Python SDK version `1.5.2` or later
> - Node.js SDK version `1.2.4` or later

## Summary pane

The summary pane provides an overview of the current session, including the room name and region, key details of the [RoomConfiguration](https://docs.livekit.io/reference/other/roomservice-api.md#roomconfiguration), agent models, metrics, and usage.

## Tool panes

The Console's debugging tools are organized into panes, each focused on a specific aspect of the session.

### Audio

The Audio pane shows live audio waveforms for all audio tracks in the session, and highlights turn detection events like agent interruptions and backchanneling for supported agents and models. See [Adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md) for more details.

### Events

The Events pane shows a live stream of agent events using the [RemoteSession](https://github.com/livekit/agents/blob/main/livekit-agents/livekit/agents/voice/remote_session.py) protocol, including:

- User and agent state transitions
- Conversation and transcription updates
- Turn detection events
- Function tool execution and results
- Model usage and performance metrics
- Errors

Filter events by type, and inspect them to understand your agent's timing and behavior, and to diagnose issues with turn-taking and tool calls.

### Session

The Session pane provides a live view of the Room's state, metadata, and configuration options. It also provides means of interacting with certain properties and features that are configurable at runtime. Use this pane to verify that your Room is configured as expected and to monitor changes to the Room's state over time.

### Participants

The Participants pane displays all [participants](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md) in the session, along with other properties including their identity, [type](https://docs.livekit.io/intro/basics/rooms-participants-tracks/participants.md#types-of-participants), attributes, and metadata. Use the attached controls to update your own participant fields.

### RPC

The RPC pane allows you to interact with agents and other participants by executing [RPC calls](https://docs.livekit.io/transport/data/rpc.md) against one or more participants in the session.

> ℹ️ **Upcoming feature**
> 
> Currently, only outbound RPC calls are supported from the console. In an upcoming release, support for subscribing and responding to inbound RPC calls will be added.

### DTMF

The DTMF pane simulates a phone keypad to send [DTMF tones](https://docs.livekit.io/telephony/features/dtmf.md) to the agent. This is useful for testing agents that are designed to respond to DTMF input, such as those used in IVR systems.

> ℹ️ **Upcoming feature**
> 
> In the future, the Console will support additional features for simulating a [SIP](https://docs.livekit.io/telephony.md) participant, such as mocking inbound phone number and dispatch rules. To debug more advanced features of SIP calls in the meantime, see [Observing live sessions](#observing-live-sessions) below.

### Metrics

The Metrics pane provides model performance data over the course of the session, including timing breakdowns for each step of the agent's inference pipeline. Use this data to compare models, tune endpointing, and identify bottlenecks in your agent's response time.

### Usage

The Usage pane keeps a cumulative tally of your agent's model usage, including the number of tokens processed, audio transcribed and generated, and other relevant metrics. Use this data to monitor your agent's resource consumption and optimize for cost and performance. For more information on model pricing, see the [LiveKit Cloud pricing page](https://livekit.com/pricing/inference).

## Observing live sessions

To debug live sessions as a hidden participant, locate an active agent session in your project's [Sessions dashboard](https://cloud.livekit.io/projects/p_/sessions) and click the **Observe in Console** button. As an observer, you can see and hear everything in the session without being seen or heard by other participants. Though you may not publish audio or video tracks as an observer, sending text and executing RPC calls is permitted.

> 🔥 **Use with caution**
> 
> Observing live sessions allows you to see and hear everything in the session, including potentially sensitive information. Use this feature with caution and always respect user privacy and comply with relevant regulations.
> 
> By default, detailed session data, transcripts, and audio are not retained after a LiveKit session ends. If you wish to retain session data for later exploration, enable [Agent observability](https://docs.livekit.io/testing/observability/insights.md) on your project.

## Additional resources

- **[Agent Console](https://cloud.livekit.io/projects/p_/agents/console)**: Open the Agent Console on your project dashboard to begin debugging an agent.

- **[Agent observability](https://docs.livekit.io/testing/observability.md)**: Guide to monitoring your agent's behavior in production.

---

This document was rendered at 2026-12-24T14:31:44.143Z.
For the latest version of this document, see [https://docs.livekit.io/testing/agent-console.md](https://docs.livekit.io/testing/agent-console.md).

To explore all LiveKit documentation, see [llms.txt](https://docs.livekit.io/llms.txt).