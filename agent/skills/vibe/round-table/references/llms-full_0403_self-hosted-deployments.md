
## Self-hosted deployments

## Overview

LiveKit agents are ready to deploy to any container orchestration system such as Kubernetes. The framework uses a worker pool model and job dispatch is automatically balanced by LiveKit server across available agent servers. The agent servers themselves spawn a new sub-process for each job, and that job is where your code and agent participant run.

## Project setup

Deploying to your own infrastructure generally requires a simple `Dockerfile` that builds and runs an agent server, and a deployment platform that scales your agent server pool based on load.

The following starter projects each include a working Dockerfile and CI configuration.

- **[Python Voice Agent](https://github.com/livekit-examples/agent-starter-python)**: A production-ready voice AI starter project for Python.

- **[Node.js Voice Agent](https://github.com/livekit-examples/agent-starter-node)**: A production-ready voice AI starter project for Node.js.

## Where to deploy

LiveKit Agents run as containers, so you can deploy them to LiveKit Cloud or to any Kubernetes cluster or similar container orchestration platform.

- **[LiveKit Cloud](https://docs.livekit.io/deploy/agents.md)**: Run your agent on the same network and infrastructure that serves LiveKit Cloud, with builds, deployment, and scaling handled for you.

## Networking

Agent servers use a WebSocket connection to register with LiveKit server and accept incoming jobs. This means that agent servers do not need to expose any inbound hosts or ports to the public internet.

With LiveKit Cloud, each agent server stays connected to the region it first connected to. It connects to a different region only when its connection drops and it reconnects. LiveKit Cloud uses this region when it decides which agent servers are closest to a room.

You may optionally expose a private [health check endpoint](https://docs.livekit.io/agents/server/options.md#health-check) for monitoring, but this is not required for normal operation. The default health check server listens on `http://0.0.0.0:8081/`. You can configure the host and port in the `AgentServer` constructor.

## Environment variables

It is best to configure your agent server with environment variables for secrets like API keys. In addition to the LiveKit variables, you are likely to need additional keys for external services your agent depends on.

For instance, an agent built with the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md) needs the following keys at a minimum:

** Filename: `.env`**

```shell
DEEPGRAM_API_KEY=<Your Deepgram API Key>
OPENAI_API_KEY=<Your OpenAI API Key>
CARTESIA_API_KEY=<Your Cartesia API Key>
LIVEKIT_API_KEY=<YOUR_API_KEY>
LIVEKIT_API_SECRET=<YOUR_API_SECRET>
LIVEKIT_URL=<your LiveKit server URL>

```

> ❗ **Project environments**
> 
> It's recommended to use a separate LiveKit instance for staging, production, and development environments. This ensures you can continue working on your agent locally without accidentally processing real user traffic.
> 
> In LiveKit Cloud, make a separate project for each environment. Each has a unique URL, API key, and secret. If you deploy your agent to LiveKit Cloud, you can use [non-production deployments](https://docs.livekit.io/deploy/agents/deployments.md) for staging and development instead.
> 
> For self-hosted LiveKit server, use a separate server for staging and production and a local server for development.

## Storage

Agent server and job processes have no particular storage requirements beyond the size of the Docker image itself (typically less than 1GB). 10GB of ephemeral storage should be more than enough to account for this and any temporary storage needs your app has.

## Memory and CPU

Memory and CPU requirements vary significantly based on the specific details of your app. For instance, agents that use [enhanced noise cancellation](https://docs.livekit.io/transport/media/noise-cancellation.md) or the [LiveKit turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md) require more CPU and memory than those that don't. In some cases, the memory requirements might exceed the amount available on a cloud provider's free tier.

LiveKit recommends 4 cores and 8GB per agent server as a starting rule for most voice AI apps. This agent server can handle 10-25 concurrent jobs, depending on the components in use.

> ℹ️ **Real world load test results**
> 
> LiveKit ran a load test to evaluate the memory and CPU requirements of a typical voice-to-voice app.
> 
> - 30 agents each placed in their own LiveKit Cloud room.
> - 30 simulated user participants, one in each room.
> - Each simulated participant published looping speech audio to the agents.
> - Each agent subscribed to the incoming audio of the user and ran the Silero VAD plugin.
> - Each agent published their own audio (simple looping sine wave).
> - One additional user participant with a corresponding voice AI agent to ensure subjective quality of service.
> 
> This test ran all agents on a single 4-Core, 8GB machine. This machine reached peak usage of:
> 
> - CPU: ~3.8 cores utilized
> - Memory: ~2.8GB used

## Rollout

Agent servers stop accepting jobs upon `SIGINT` or `SIGTERM`. Any job still running on the agent server continues to run to completion. It's important that you configure a large enough grace period such that your jobs can finish without interrupting the user experience.

Voice AI apps might require a 10+ minute grace period to allow for conversations to finish.

Different deployment platforms have different ways of setting this grace period. In Kubernetes, it's the `terminationGracePeriodSeconds` field in the pod spec.

Consult your deployment platform's documentation for more information.

## Load balancing

LiveKit server includes a built-in balanced job distribution system. This system performs round-robin distribution with a single-assignment principle that ensures each job is assigned to only one agent server. If an agent server fails to accept the job within a predetermined timeout period, the job is sent to another available agent server instead.

LiveKit Cloud additionally exercises geographic affinity to prioritize matching users and agent servers that are geographically closest to each other. This ensures the lowest possible latency between users and agents.

## Agent server availability

Agent server availability is defined by the `load_fnc` and `load_threshold` parameters in the `AgentServer` constructor. The `load_fnc` must return a value between 0 and 1, indicating how busy the agent server is. `load_threshold` is the load value above which the agent server stops accepting new jobs.

The default `load_fnc` is overall CPU utilization, and the default `load_threshold` is `0.7`.

In a custom deployment, you can override `load_fnc` and `load_threshold` to match the scaling behavior of your environment and application.

LiveKit Cloud offers each new job to agent servers in the closest region that has capacity first. It moves to another agent server or region when an agent server reports that it's full or refuses the job. This means an agent server that is overloaded but still reports that it's available keeps getting new jobs. Set `load_fnc` and `load_threshold` so that each agent server reports that it's full before it gets too busy to start new jobs quickly.

## Autoscaling

To handle variable traffic patterns, add an autoscaling strategy to your deployment platform. Your autoscaler should use the same underlying metrics as your `load_fnc` (the default is CPU utilization) but should scale up at a _lower_ threshold than your agent server's `load_threshold`. This ensures continuity of service by adding new agent servers before existing ones go out of service. For example, if your `load_threshold` is `0.7`, you should scale up at `0.5`.

Since voice agents are typically long running tasks (relative to typical web requests), rapid increases in load are more likely to be sustained. In technical terms: spikes are less spikey. For your autoscaling configuration, you should consider _reducing_ cooldown/stabilization periods when scaling up. When scaling down, consider _increasing_ cooldown/stabilization periods because agent servers take time to drain.

For example, if deploying on Kubernetes using a Horizontal Pod Autoscaler, see [stabilizationWindowSeconds](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#default-behavior).

## LiveKit Cloud dashboard

You can use LiveKit Cloud for media transport and agent observability regardless of whether your agents are deployed to a custom environment. To learn more, see the [Agent observability](https://docs.livekit.io/testing/observability.md) topic.

## Job crashes

Job crashes are written to agent server logs for monitoring. If a job process crashes, it doesn't affect the agent server or other jobs. If the agent server crashes, all child jobs are terminated.

---

### Administration

---

## Administration overview

## Overview

Manage your LiveKit Cloud project with administration tools for configuring access controls, monitoring usage, and managing billing.

### Workspaces (Enterprise)

Enterprise customers use workspaces to group projects under shared billing and quotas. At project creation, workspace admins choose either default access (each workspace member joins the project with their workspace role) or custom access (the admin selects which workspace members can access the project and their roles). Only workspace admins can manage workspace-level settings.

## Administration topics

Learn more about managing your LiveKit deployment with these topics.

| Component | Description | Use cases |
| --- | --- | --- |
| **Regions** | Configure and manage regional traffic and agent deployments for improved latency and redundancy, or to comply with local regulatory restrictions and meet data residency requirements. | Deploying agents in multiple regions, optimizing latency, managing regional deployments, and regulatory compliance. |
| **Configuring firewalls** | Configure firewall rules to control access to your LiveKit Cloud rooms and restrict connections based on IP addresses or ranges. | Securing rooms, restricting access by location, and implementing IP-based access controls. |
| **HIPAA** | Request a Business Associate Agreement (BAA) for healthcare apps that handle PHI. | Handling protected health information in healthcare apps. |
| **Quotas & limits** | Understand LiveKit Cloud quotas, limits, and how usage is calculated across different plans and features. | Planning capacity, understanding billing, and optimizing resource usage. |
| **Billing** | Manage your LiveKit Cloud billing, view usage, update payment methods, and understand how charges are calculated. | Managing subscriptions, viewing usage, and understanding costs. |
| **Analytics API** | Access usage, performance, and quality metrics programmatically through the Analytics API for integration with your own systems. | Building custom dashboards, monitoring usage, and integrating metrics into existing tools. |

## In this section

Manage your LiveKit Cloud project settings and configuration.

- **[Regions](https://docs.livekit.io/deploy/admin/regions.md)**: Configure and manage regional traffic and agent deployments.

- **[Development token server](https://docs.livekit.io/frontends/build/authentication/development-token-server.md)**: Generate development tokens from LiveKit Cloud.

- **[Configuring firewalls](https://docs.livekit.io/deploy/admin/firewall.md)**: Configure firewall rules to control access to your rooms.

- **[HIPAA](https://docs.livekit.io/deploy/admin/hipaa.md)**: Request a BAA for apps that handle PHI.

- **[Quotas & limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md)**: Understand quotas, limits, and usage calculations.

- **[Billing](https://docs.livekit.io/deploy/admin/billing.md)**: Manage your LiveKit Cloud billing and subscriptions.

- **[Analytics API](https://docs.livekit.io/deploy/admin/analytics-api.md)**: Access usage and performance metrics programmatically.

---

#### Regions

---

## Regions

## Overview

LiveKit is a globally distributed service and regions represent geographic locations where services run. Users of LiveKit apps connect to the closest server, or _edge_, to minimize latency and improve the overall realtime experience.

Using default regions and allowing LiveKit to route traffic to the closest server is typically the best approach. However, in some cases, you might need to make explicit decisions about region assignment, or restrict traffic to a specific region.

## Regions topics

Learn more about managing regions for your LiveKit apps with these topics.

| Component | Description | Use cases |
| --- | --- | --- |
| [Region pinning](https://docs.livekit.io/deploy/admin/regions/region-pinning.md) | Restrict LiveKit Cloud network traffic to a specific region. | Isolating signaling and media to a specific region. |
| [Regions, regional endpoints, and static IPs](https://docs.livekit.io/deploy/admin/regions/endpoints.md) | Reach a specific region with regional endpoints, and allowlist LiveKit Cloud traffic with static IP ranges. | Connecting to specific regions and allowlisting traffic in a firewall. |
| [Agent deployment](https://docs.livekit.io/deploy/admin/regions/agent-deployment.md) | Configure and manage agent deployments across multiple regions. | Deploying agents in multiple regions, optimizing latency, and managing regional deployments. |
| [Region pinning for telephony](https://docs.livekit.io/telephony/features/region-pinning.md) | Isolate telephony traffic to a specific region to comply with local telephony regulations. | Complying with local telephony regulations and isolating calls to specific regions. |
| [Observability data residency](https://docs.livekit.io/testing/observability/data-residency.md) | Choose the project data region that determines where LiveKit Cloud stores your project data. | Selecting a data region at project creation, and meeting regional storage requirements. |
| [EU data residency](https://docs.livekit.io/deploy/admin/regions/data-residency.md) | Configure LiveKit to keep your agent stack and its data within the European Union. | Meeting GDPR and EU data residency requirements. |
