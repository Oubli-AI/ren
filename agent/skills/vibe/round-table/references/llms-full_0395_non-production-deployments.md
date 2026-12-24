
## Non-production deployments

## Overview

A deployment is an additional named copy of an existing agent. Each deployment runs the same agent image as production under a different name. Use deployments to stage changes, test against real infrastructure, or share preview builds without affecting the version your users connect to.

> ℹ️ **Deployments vs. deployment management**
> 
> This page is about non-production deployments. To learn how to configure, deploy, and roll back agents in general, see [Deployment management](https://docs.livekit.io/deploy/agents/managing-deployments.md).

Every agent has a reserved deployment named `production`, which is created automatically. You can't create or delete a deployment named `production`, and it's the default target when you omit the `--deployment` flag. Non-production deployments are additional copies that you create, test, and delete as needed.

### Deployment names

A deployment name must satisfy the following requirements.

- Start and end with an alphanumeric character.
- Contain only alphanumeric characters, `-`, `_`, and `.`.
- Be a maximum of 22 characters long.

If you omit the deployment name, commands target `production`. Invalid names are rejected with an error rather than being dispatched to production.

> ⚠️ **Version requirements**
> 
> Deployments require an up-to-date [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#updates) and one of the following agent SDKs:
> 
> - Python: `livekit-agents` 1.6.0 or later.
> - Node.js: `@livekit/agents` 1.7.1 or later.
> 
> Earlier versions don't register the agent worker under its deployment. The worker registers as `production` instead, so dispatches that target a non-production deployment never reach it **and that worker serves production traffic**. Upgrade before you create a deployment.

## When to use a deployment

Use a deployment when you want a copy of your agent with the following characteristics:

- The same image as production.
- Isolated from production traffic.
- Can be created and torn down without a production redeploy.
- Sleeps when idle and only costs compute while awake.

Common cases are a `staging` deployment that mirrors production for pre-release testing, or a short-lived `dev` deployment for a single change.

> ❗ **Requires Ship plan or higher**
> 
> Non-production deployments are only available on the **Ship** plan or higher. To upgrade, see the [pricing](https://livekit.com/pricing) page for details. For per-plan deployment limits, see [Quotas](#quotas).

## Lifecycle

Non-production deployments behave differently from the `production` deployment:

| Behavior | Production | Non-production deployment |
| --- | --- | --- |
| Startup | Stays warm on paid plans | Always cold-booted |
| Idle | Stays running on paid plans | Sleeps |
| Incoming session while asleep | N/A | Wakes on demand |
| Redeploy | Drains in-flight sessions | Immediately disconnects active sessions |
| Rollback | Drains in-flight sessions | Not supported |

When a non-production deployment is idle, it scales to zero and sleeps. The next request for that deployment wakes it, which adds a short cold-start delay before the first session connects. On paid plans (Ship and Scale), `production` stays warm and doesn't scale to zero; on the Build (free) plan, `production` also scales to zero when idle. See [Cold start](https://docs.livekit.io/deploy/agents/managing-deployments.md#cold-start) for details.

> ⚠️ **No drain period for non-production redeploys**
> 
> There is no drain period when restarting or redeploying a non-production deployment. These actions immediately disconnect active sessions. Rollback isn't supported for non-production deployments. Only `production` can be rolled back, and production redeploys and rollbacks drain normally, giving active sessions up to 1 hour to complete. Use non-production deployments only for traffic that can tolerate interruptions.

### Billing

Compute is billed only while a deployment is awake. Sleeping deployments don't incur any costs. Deployment compute is included in the parent agent's compute usage.

## Quotas

Each plan allows a fixed number of non-production deployments per agent. The `production` deployment doesn't count against this quota.

| Plan | Non-production deployments per agent |
| --- | --- |
| Build (free) | 0 |
| Ship | 2 |
| Scale | 5 |
| Enterprise | 5 (customizable) |

A deployment counts against the quota whether it's awake or sleeping. To free a deployment, delete it with [`lk agent delete --deployment <name>`](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md#delete).

## Branch on deployment name at runtime

LiveKit Cloud sets the `LIVEKIT_AGENT_DEPLOYMENT` environment variable on every agent's containers, regardless of which deployment it runs in. A non-production deployment sets it to the deployment name (for example, `staging`); the `production` deployment sets it to an empty string. You can read this variable at runtime to branch on the current deployment. For example, you can use it to select a deployment-specific secret.

Secrets are shared so each deployment of an agent has access to the same set of secret keys. To vary behavior or credentials per deployment, read the `LIVEKIT_AGENT_DEPLOYMENT` environment variable at runtime and branch based on its value.

A common pattern is to prefix secret keys by deployment (for example, `STAGING_OPENAI_API_KEY`, `DEV_OPENAI_API_KEY`) and selecting the appropriate key in code.

**Python**:

```python
import os

from livekit.agents import JobContext


def resolve_openai_key() -> str:
    # Empty string means production.
    deployment = os.environ.get("LIVEKIT_AGENT_DEPLOYMENT", "")

    if deployment == "staging":
        return os.environ["STAGING_OPENAI_API_KEY"]
    if deployment == "dev":
        return os.environ["DEV_OPENAI_API_KEY"]
    return os.environ["OPENAI_API_KEY"]


async def entrypoint(ctx: JobContext):
    openai_key = resolve_openai_key()
    # ... configure your agent with openai_key

```

---

**Node.js**:

```typescript
function resolveOpenAIKey(): string {
  // Empty string means production.
  const deployment = process.env.LIVEKIT_AGENT_DEPLOYMENT ?? '';

  if (deployment === 'staging') {
    return process.env.STAGING_OPENAI_API_KEY!;
  }
  if (deployment === 'dev') {
    return process.env.DEV_OPENAI_API_KEY!;
  }
  return process.env.OPENAI_API_KEY!;
}

const openaiKey = resolveOpenAIKey();
// ... configure your agent with openaiKey

```

> ℹ️ **Per-deployment secrets planned for future release**
> 
> Isolated, per-deployment secrets are planned for a future release. Until then, use the [shared secret prefix convention](#env-var) described in this section.

## Walkthrough

This walkthrough creates an agent, deploys a `staging` copy, promotes it to production, then tears it down. It assumes you already have a [working agent](https://docs.livekit.io/agents/start/voice-ai.md) and are familiar with the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md).

1. Create the agent from your agent project directory. This also creates the reserved `production` deployment:

   ```shell
   lk agent create .

   ```
2. Deploy a `staging` copy from the same working directory. This builds and pushes the image under the `staging` deployment:

   ```shell
   lk agent deploy --deployment staging

   ```
3. Exercise the deployment by dispatching to it (see [Dispatch to a deployment](#dispatch-to-a-deployment)). The first request wakes the deployment from sleep.
4. When the change looks good, promote the `staging` image to production with no rebuild:

   ```shell
   lk agent promote --deployment staging

   ```
5. Delete the `staging` deployment to make room for another deployment. Omitting `--deployment` would delete the whole agent, so always pass the name:

   ```shell
   lk agent delete --deployment staging

   ```

> 🔥 **Deleting the whole agent**
> 
> `lk agent delete` without `--deployment` deletes the **entire agent**, including production. To remove only a non-production deployment, always pass `--deployment <name>`.

## Dispatch to a deployment

Deployment is an optional field anywhere you specify an agent. Omit it to target `production`. For the full dispatch reference, see [Agent dispatch](https://docs.livekit.io/agents/server/agent-dispatch.md#deployments).

For example, dispatch to a deployment from a token:

```shell
lk token create --join --open meet --agent steve-agent --deployment staging

```

The agent worker itself needs no code change to register under a deployment. LiveKit Cloud sets `LIVEKIT_AGENT_DEPLOYMENT` on the deployment's containers automatically, and a supported SDK registers the worker under that deployment.

## Observability

Currently, **only the `production` deployment emits metrics** to [Agent insights](https://docs.livekit.io/testing/observability/insights.md). Per-deployment metrics are planned. To debug a non-production deployment, use [logs](https://docs.livekit.io/deploy/agents/logs.md):

```shell
lk agent logs --deployment staging --log-type deploy

```

> ℹ️ **Managing deployments in the dashboard**
> 
> Deployments are created and managed through the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli). In the dashboard, you can select a deployment when dispatching through the [Agent Console](https://docs.livekit.io/testing/agent-console.md) and [SIP dispatch rules](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule.md).

## Continuous integration

The [`livekit/deploy-action`](https://github.com/livekit/deploy-action) GitHub Action deploys to the `production` deployment. It doesn't accept a deployment name, so to deploy a non-production deployment from CI, run the [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment.md#deploy) directly with `--deployment`. Set `LIVEKIT_LEGACY_AUTH=1` so that the CLI [authenticates with the API key](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#api-key-auth):

```yaml
name: Deploy staging
on:
  pull_request:

jobs:
  deploy:
    runs-on: ubuntu-latest
    env:
      LIVEKIT_LEGACY_AUTH: '1'
      LIVEKIT_URL: ${{ secrets.LIVEKIT_URL }}
      LIVEKIT_API_KEY: ${{ secrets.LIVEKIT_API_KEY }}
      LIVEKIT_API_SECRET: ${{ secrets.LIVEKIT_API_SECRET }}
    steps:
      - uses: actions/checkout@v4
      - run: curl -sSL https://get.livekit.io/cli | bash
      - run: lk agent deploy --deployment staging

```

## FAQ

Frequently asked questions about deployments and agents.

### Does this affect the production agent?

No. Production keeps its own lifecycle, resources, and traffic. Creating, deploying, or deleting a non-production deployment never changes production.

### Are secrets isolated between deployments?

No. All deployments of an agent share the same secrets. Use the `LIVEKIT_AGENT_DEPLOYMENT` environment variable to branch on the deployment name and use a prefix convention (for example `STAGING_OPENAI_API_KEY`) to vary credentials per deployment. Per-deployment secrets are planned for a future release.

### What happens when a deployment is idle?

It sleeps (that is, scales to zero) and incurs no billing costs while sleeping. The next request wakes it on demand, resulting in a short cold-start delay before the first session connects.

### Does redeploy drain in-flight sessions on a non-production deployment?

No. There is no drain period for non-production deployments, so restart and redeploy immediately disconnect active sessions. Rollback isn't supported for non-production deployments. The `production` deployment drains on redeploy and rollback as expected.

### Can free-tier customers use deployments?

No. Deployments are available on the **Ship** plan or higher. The Build plan allows zero non-production deployments. To upgrade, see the [pricing](https://livekit.com/pricing) page for details.

### Are there per-deployment secrets?

Per-deployment secrets are planned for a future release. In the meantime, you can use the [shared-secret prefix](#env-var) convention to use different secrets for different deployments.

### Where can I get help?

Ask questions and share what you're building in the [LiveKit community forum](https://community.livekit.io). Direct email support from the LiveKit team is available to projects on the **Ship** plan or higher. To compare plans and the support each one includes, see the [pricing](https://livekit.com/pricing) page.
