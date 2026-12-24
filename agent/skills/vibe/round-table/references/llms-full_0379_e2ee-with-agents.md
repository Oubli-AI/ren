
## E2EE with agents

## Overview

A LiveKit agent is just another participant in the room, so it needs the shared encryption key to publish and subscribe to encrypted media. The same key encrypts the agent's outbound audio (such as TTS) and decrypts inbound media from clients (such as user speech for STT). Pass an `E2EEOptions` to `ctx.connect` inside your job entrypoint, using the same shared key the clients use.

See [Key distribution](https://docs.livekit.io/transport/encryption.md#key-distribution) for guidance on delivering the shared key to your agent and clients securely.

## Enable E2EE in your agent

Connect to the room with `ctx.connect` _before_ starting your `AgentSession`. If you let `AgentSession.start` connect for you, there's no place to pass encryption options.

**Python**:

```python
import os

from livekit import rtc
from livekit.agents import JobContext, AgentSession

@server.rtc_session(agent_name="my-agent")
async def entrypoint(ctx: JobContext):
    # Connect with E2EE before starting the session
    await ctx.connect(
        encryption=rtc.E2EEOptions(
            key_provider_options=rtc.KeyProviderOptions(
                shared_key=os.environ["LIVEKIT_E2EE_KEY"].encode(),
            ),
        ),
    )

    session = AgentSession(
        # ... configure your session ...
    )
    await session.start(agent=MyAgent(), room=ctx.room)

```

---

**Node.js**:

```typescript
import { JobContext, defineAgent, voice } from '@livekit/agents';
import type { E2EEOptions } from '@livekit/rtc-node';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const e2ee: E2EEOptions = {
      keyProviderOptions: {
        sharedKey: new TextEncoder().encode(process.env.LIVEKIT_E2EE_KEY!),
      },
    };

    // Connect with E2EE before starting the session
    await ctx.connect(e2ee);

    const session = new voice.AgentSession({ /* ... configure your session ... */ });
    await session.start({ agent: new MyAgent(), room: ctx.room });
  },
});

```

> 🔥 **Missing or mismatched key**
> 
> If the agent connects to a room with E2EE enabled but doesn't pass a matching key, it can't decrypt inbound media. The agent joins, but STT never produces transcripts, so the LLM never receives input and the agent never speaks. Check the agent logs for decryption errors and confirm the shared key matches the one used by clients.

## Distributing the key to your agent

Treat the shared key like any other secret. Common patterns:

- Load it from an environment variable or secret manager at worker startup.
- Pass it through job metadata when dispatching the agent, so different rooms can use different keys.
- Don't hardcode keys in source.

## Per-participant keys and key rotation

This page only covers the shared-key case. If your application requires unique keys per participant or key rotation during a room's lifetime, you'll need a custom key provider. See [Using a custom key provider](https://docs.livekit.io/transport/encryption/start.md#custom-key-provider) for details.

---

### Self-hosting

---

## Self-hosting overview

## Overview

Self-host LiveKit servers for full control over your infrastructure, data, and configuration. Self-hosting enables you to deploy LiveKit on your own infrastructure, whether for local development, production deployments on virtual machines or Kubernetes, or distributed multi-region setups.

Self-hosting gives you complete control over your deployment, allowing you to customize configuration, manage your own data, and scale according to your specific needs. You can deploy LiveKit servers on a variety of platforms, from local development environments to production-grade infrastructure. You can also deploy LiveKit Agents to your own infrastructure, connecting them to your self-hosted LiveKit server.

### Comparing self-hosted to LiveKit Cloud

When building with LiveKit, you can either self-host the open-source server or use the managed LiveKit Cloud service.

#### AI agents

|  | Self-hosted | LiveKit Cloud |
| --- | --- | --- |
| [**Agents framework**](https://docs.livekit.io/agents.md) | Full support | Full support |
| **Managed agent hosting** | N/A, you run and scale agent servers yourself. | Included: [deploy agents](https://docs.livekit.io/deploy/agents.md) to LiveKit Cloud with automatic scaling, managed builds, and instant rollback. |
| [**Agent Builder**](https://docs.livekit.io/agents/start/builder.md) | N/A | Included |
| [**Built-in inference**](https://docs.livekit.io/agents/models/inference.md) | N/A, bring your own model provider API keys. | Included, with custom voice clones on paid plans. |
| [**Agent observability**](https://docs.livekit.io/testing/observability/insights.md) | Custom / external, using OpenTelemetry data hooks. | Included: built-in observability stack with transcripts, traces, session recordings, and log drains. |
| [**Noise cancellation**](https://docs.livekit.io/transport/media/noise-cancellation.md) | Client-side WebRTC cancellation; ai-coustics supported with your own license key. | Client-side WebRTC cancellation, plus enhanced models (ai-coustics, Krisp). |

#### Telephony

|  | Self-hosted | LiveKit Cloud |
| --- | --- | --- |
| [**SIP & telephony**](https://docs.livekit.io/telephony.md) | Full support, SIP service deployed as a separate service. | Full support |
| **Phone numbers** | Bring your own SIP trunking provider. | Native [LiveKit Phone Numbers](https://docs.livekit.io/telephony/start/phone-numbers.md), plus support for external SIP trunks. |
| **Noise cancellation** | N/A | [Krisp noise cancellation](https://docs.livekit.io/telephony.md#noise-cancellation-for-calls) applied at the SIP trunk for inbound and outbound calls. |

#### Media and transport

|  | Self-hosted | LiveKit Cloud |
| --- | --- | --- |
| **[Realtime media](https://docs.livekit.io/transport.md) (audio, video, data)** | Full support | Full support |
| **[Egress](https://docs.livekit.io/transport/media/ingress-egress/egress.md) (recording, streaming)** | Full support, deployed as a separate service. | Full support, included with every project. |
| **[Ingress](https://docs.livekit.io/transport/media/ingress-egress/ingress.md) (RTMP, WHIP, SRT ingest)** | Full support, deployed as a separate service. | Full support, included with every project. |
| [**End-to-end encryption**](https://docs.livekit.io/transport/encryption.md) | Full support | Full support |
| [**Webhooks**](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md) | Full support | Full support |

#### Platform and operations

|  | Self-hosted | LiveKit Cloud |
| --- | --- | --- |
| **Who manages it** | You | LiveKit |
| **Architecture** | Single-home SFU | Global mesh SFU |
| **Connection model** | Single server per room | Each user connects to the [nearest edge](https://docs.livekit.io/deploy/admin/regions.md). |
| **Room capacity** | Up to ~3,000 | [Project concurrency limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md#concurrency-limits) apply. You can also set a [per-room limit](https://docs.livekit.io/reference/other/roomservice-api.md#createroom). |
| **Regions & data residency** | Regions you deploy to | Global edge network, with [region pinning](https://docs.livekit.io/deploy/admin/regions/region-pinning.md) for data residency requirements. |
| **Analytics & telemetry** | Custom / external | LiveKit Cloud dashboard, plus [Analytics API](https://docs.livekit.io/deploy/admin/analytics-api.md) on Scale plans. |
| [**Access token revocation**](https://docs.livekit.io/frontends/reference/tokens-grants.md#token-revocation) | N/A | Included |
| **Uptime target** | N/A | 99.99% |

## Self-hosting topics

When self-hosting LiveKit, you can deploy agents to your own infrastructure alongside your LiveKit server. Agents connect to your self-hosted server and run on your own resources. See [Custom agent deployments](https://docs.livekit.io/deploy/custom/deployments.md) for details on deploying agents to Kubernetes, Render, or other container orchestration systems.

Manage your self-hosted LiveKit deployment with these topics.

| Topic | Description | Use cases |
| --- | --- | --- |
| **Running locally** | Get LiveKit running locally for development and testing with minimal setup. | Local development, testing, and prototyping. |
| **Deployment** | Deploy LiveKit servers to production with SSL, load balancing, and TURN configuration. | Production deployments, secure configurations, and network setup. |
| **Virtual machines** | Deploy LiveKit servers on virtual machines for production use. | VM-based deployments, cloud infrastructure, and traditional server setups. |
| **Kubernetes** | Deploy LiveKit servers on Kubernetes clusters for scalable, containerized deployments. | Container orchestration, scalable deployments, and cloud-native infrastructure. |
| **Distributed multi-region** | Deploy LiveKit servers across multiple regions for global distribution. | Global deployments, low-latency access, and multi-region redundancy. |
| **Firewall configuration** | Configure firewalls and network settings for your LiveKit deployment. | Network security, port management, and access control. |
| **Benchmarks** | Measure and optimize performance of your self-hosted LiveKit deployment. | Performance testing, capacity planning, and optimization. |
| **Egress** | Set up egress services for recording and streaming from your self-hosted deployment. | Recording rooms, streaming to platforms, and media export. |
| **Ingress** | Set up ingress services to bring external media sources into your LiveKit rooms. | RTMP ingest, WHIP streams, and external media integration. |
| **SIP server** | Deploy and configure SIP servers for telephony integration with your self-hosted LiveKit. | Phone call integration, SIP trunking, and telephony features. |

## In this section

Learn how to self-host LiveKit servers:

- **[Running locally](https://docs.livekit.io/transport/self-hosting/local.md)**: Get LiveKit running locally for development and testing.

- **[Deployment](https://docs.livekit.io/transport/self-hosting/deployment.md)**: Deploy LiveKit servers to production with SSL, load balancing, and TURN configuration.

- **[Virtual machines](https://docs.livekit.io/transport/self-hosting/vm.md)**: Deploy LiveKit servers on virtual machines for production use.

- **[Kubernetes](https://docs.livekit.io/transport/self-hosting/kubernetes.md)**: Deploy LiveKit servers on Kubernetes clusters for scalable, containerized deployments.

- **[Distributed multi-region](https://docs.livekit.io/transport/self-hosting/distributed.md)**: Deploy LiveKit servers across multiple regions for global distribution.

- **[Firewall configuration](https://docs.livekit.io/transport/self-hosting/ports-firewall.md)**: Configure firewalls and network settings for your LiveKit deployment.

- **[Benchmarks](https://docs.livekit.io/transport/self-hosting/benchmark.md)**: Measure and optimize performance of your self-hosted LiveKit deployment.

- **[Egress](https://docs.livekit.io/transport/self-hosting/egress.md)**: Set up egress services for recording and streaming from your self-hosted deployment.

- **[Ingress](https://docs.livekit.io/transport/self-hosting/ingress.md)**: Set up ingress services to bring external media sources into your LiveKit rooms.

- **[SIP server](https://docs.livekit.io/transport/self-hosting/sip-server.md)**: Deploy and configure SIP servers for telephony integration with your self-hosted LiveKit.
