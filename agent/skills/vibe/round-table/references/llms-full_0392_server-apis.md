
## Server APIs

Inlined later as [Overview](https://docs.livekit.io/reference.md).

---

## Manage & Deploy

### Get Started

---

## Introduction

## Overview

LiveKit provides tools for deploying and managing your realtime apps in production. Whether you choose the fully managed LiveKit Cloud or deploy to custom environments, you have access to deployment options, runtime logging, and administration tools that keep your apps reliable, scalable, and maintainable.

Deploying with LiveKit means you can focus on building your app while LiveKit handles the complexity of WebRTC infrastructure, scaling, and global distribution. Deploy to the infrastructure that fits your needs, manage secrets and builds, and follow runtime logs from the CLI or the dashboard.

## Key concepts

Understand these core concepts to deploy and manage effective LiveKit applications.

### Observability and logs

Observability covers two layers. [Agent observability](https://docs.livekit.io/testing/observability.md) in the **Test & Evaluate** section focuses on what happens during a conversation, such as what the agent said or whether a tool call succeeded. This section focuses on the service running your agent, including the agent server and its processes.

- **[Logs](https://docs.livekit.io/deploy/agents/logs.md)**: Follow runtime and build logs for your deployed agents.

### Agent deployment

Deploy your agents to LiveKit Cloud to run them on LiveKit's global network and infrastructure. LiveKit Cloud provides automatic scaling and load balancing, ensuring capacity for new sessions up to the limits of your plan.

- **[Deploying agents overview](https://docs.livekit.io/deploy/agents.md)**: Learn how to deploy your agents to LiveKit Cloud.

## Getting started

Choose your deployment path to get started:

- **[Deploy agents to LiveKit Cloud](https://docs.livekit.io/deploy/agents.md)**: Deploy your agents to LiveKit Cloud's fully managed infrastructure.

- **[Monitor your agents](https://docs.livekit.io/testing/observability.md)**: Set up observability to monitor and analyze your agent sessions.

## Additional resources

For complete deployment documentation, API references, and advanced topics, see the [Reference](https://docs.livekit.io/reference.md) section.

- **[Agent CLI reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md)**: Complete CLI reference for deploying agents to LiveKit Cloud.

- **[Server APIs](https://docs.livekit.io/reference.md#server-apis)**: API reference for managing LiveKit servers and deployments.

- **[Events and error handling](https://docs.livekit.io/reference/agents/events.md)**: Learn about LiveKit events and how to handle errors in your deployments.

---

### Agent deployment

---

## Agent deployment overview

## Overview

Deploy your agents to LiveKit Cloud to run them on LiveKit's global network and infrastructure. LiveKit Cloud provides automatic scaling and load balancing, ensuring capacity for new sessions up to the limits of your plan. Deploy your agent with a single LiveKit CLI command.

> ℹ️ **Note**
> 
> For deployments to other environments, see [Self-hosted deployments](https://docs.livekit.io/deploy/custom/deployments.md).

### Dashboard

The LiveKit Cloud dashboard provides a view into the status of your deployed and self-hosted agents.

- **Realtime metrics**: Monitor session count, agent status, and more.
- **Error tracking**: Identify and diagnose errors in agent sessions.
- **Usage and limits**: Track usage, billing, and limits.

- **[Agents dashboard](https://cloud.livekit.io/projects/p_/agents)**: Monitor and manage your deployed agents in the LiveKit Cloud dashboard.

## Agent deployment quickstart

New to deploying agents? Follow the quickstart guide to deploy your first agent to LiveKit Cloud.

- **[Agent deployment quickstart](https://docs.livekit.io/deploy/agents/quickstart.md)**: Quickstart guide for deploying your first agent to LiveKit Cloud.

## Deployment management

Use the LiveKit CLI to configure, deploy, and manage your agent deployments. The deployment management page covers configuration, deploying new versions, rolling back, and understanding cold starts.

- **[Deployment management](https://docs.livekit.io/deploy/agents/managing-deployments.md)**: Configure, deploy, and manage your agent deployments.

## Secrets management

Securely store and manage sensitive information like API keys, database credentials, and authentication tokens for your agent deployments. LiveKit Cloud encrypts and securely injects these values into your agent containers at runtime.

- **[Secrets management](https://docs.livekit.io/deploy/agents/secrets.md)**: Securely manage API keys and other sensitive data.

## Logs

Monitor and debug your deployed agents with runtime, build, and session logs.

- **[Logs](https://docs.livekit.io/deploy/agents/logs.md)**: View and collect logs from your deployed agents.

## Log drains

For agents deployed to LiveKit Cloud, forward runtime logs to an external monitoring service like Datadog, CloudWatch, Sentry, or New Relic for centralized search, alerting, and long-term retention. [Agent insights](https://docs.livekit.io/testing/observability/insights.md) stores per-session logs, but server-level events like crashes and startup failures happen outside of any session. To keep a record of them, use a log drain.

- **[Log drains](https://docs.livekit.io/deploy/agents/log-drains.md)**: Set up log forwarding to your monitoring stack.

## Builds and Dockerfiles

Configure the build process for your agent containers, including Dockerfile setup, build context, and build timeouts. LiveKit Cloud builds container images based on your code and Dockerfile.

- **[Builds and Dockerfiles](https://docs.livekit.io/deploy/agents/builds.md)**: Guide to the LiveKit Cloud build process, plus Dockerfile templates and resources.
