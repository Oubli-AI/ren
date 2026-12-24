
## LiveKit Cloud billing

## Pricing

Refer to the following pages for current pricing information:

- **[LiveKit Cloud pricing](https://livekit.com/pricing)**: Current pricing, limits, and quotas for LiveKit Cloud plans.

- **[LiveKit Inference pricing](https://livekit.com/pricing/inference)**: Current pricing for LiveKit Inference models.

> ⚠️ **Prohibited usage**
> 
> Attempting to manipulate or circumvent billing through any means violates the LiveKit [Terms of Service](https://livekit.io/legal/terms-of-service). If suspicious activity is detected, your account may be suspended or terminated.

## Plans

LiveKit Cloud offers the Build, Ship, and Scale plans, plus Enterprise plans with custom limits for larger deployments. To compare plans, see [LiveKit Cloud pricing](https://livekit.com/pricing). To discuss an Enterprise plan, [contact sales](https://livekit.com/contact-sales).

Early-stage startups can apply to the [LiveKit startup program](https://livekit.com/startups) for a year of the Scale plan and additional LiveKit Cloud credits.

## Resource metering

All LiveKit Cloud pricing plans include usage-based pricing, metered by resource consumption. The following sections provide more information about how each specific type of resource is metered. For information on quotas and limits, see the [Quotas and limits](https://docs.livekit.io/deploy/admin/quotas-and-limits.md) guide.

> ℹ️ **Rounding up**
> 
> Each individual resource usage is rounded up to the minimum increment prior to summation. For example, a data transfer of 0.001 GB is billed as 0.01 GB, and one of 0.011 GB is billed as 0.02 GB.

### Realtime media and data

LiveKit Cloud transport services, including [WebRTC media](https://docs.livekit.io/transport/media.md), [SIP trunking](https://docs.livekit.io/telephony/start/sip-trunk-setup.md), [Stream import](https://docs.livekit.io/transport/media/ingress-egress/ingress.md), and [Recording and export](https://docs.livekit.io/transport/media/ingress-egress/egress.md), are metered on a combination of **time** and **data transfer**. The following table shows the units and minimum increments for each resource.

| Resource type | Unit | Minimum increment |
| --- | --- | --- |
| Time | Second | 1 second |
| Data transfer | GB | 0.01 GB |

WebRTC media and SIP trunking sessions have a 10-second minimum per session. Stream import, recording, and export are metered from the first second.

### Agent deployment

Agents deployed to LiveKit Cloud are metered by **agent session time**, in increments of 1 second with a 10-second minimum per session. This reflects the amount of time the agent is actively connected to a WebRTC or SIP-based session.

Metering starts after the agent connects to the room. Metering stops when either the room ends or the agent disconnects, whichever occurs first. If an agent receives a job but never connects to the room, no metering occurs.

To explicitly end a session and stop metering, call `ctx.shutdown()` in your entrypoint function:

**Python**:

```python
async def entrypoint(ctx: JobContext):
    try:
        await ctx.connect()
        # ... agent logic ...
    except Exception as e:
        logger.error(f"Error: {e}")
        ctx.shutdown()

```

---

**Node.js**:

```typescript
export default defineAgent({
  entry: async (ctx: JobContext) => {
    try {
      await ctx.connect();
      // ... agent logic ...
    } catch (e) {
      logger.error(`Error: ${e}`);
      ctx.shutdown();
    }
  },
});

```

### Agent observability

Agent observability is metered in two ways. First, by [events](https://docs.livekit.io/testing/observability/insights.md#events), which include individual transcripts, observations, and logs. Second, by [recorded audio](https://docs.livekit.io/testing/observability/insights.md#audio), in increments of 1 second with a 10-second minimum per session.

The following table shows the units and minimum increments for each resource.

| Resource type | Unit | Minimum increment |
| --- | --- | --- |
| Transcripts, observations, and logs | Event | 1 event |
| Recorded audio | Second | 1 second |

### LiveKit Inference

LiveKit Inference usage is metered by **tokens**, **time**, **characters**, or **requests**, depending on the specific resource, according to the following table.

| Model type | Unit | Minimum increment |
| --- | --- | --- |
| STT | Seconds (connection time) | 1 second |
| LLM | Tokens (input and output) | 1 token |
| TTS | Characters (text) | 1 character |
| Multimodal turn detection (self-hosted agents) | Requests (predictions) | 1 request |
| Adaptive interruption handling (self-hosted agents) | Requests (overlapping speech checks) | 1 request |

Turn detection and interruption usage from agents deployed to LiveKit Cloud is included at no extra cost. For how self-hosted usage is metered, see [Multimodal turn detection](https://docs.livekit.io/deploy/admin/quotas-and-limits.md#audio-turn-detection) and [Adaptive interruption handling](https://docs.livekit.io/deploy/admin/quotas-and-limits.md#adaptive-interruption-handling) on the Quotas and limits page.

### LiveKit Phone Numbers

LiveKit Phone Numbers are metered by the **second** of inbound call time, plus a small fixed monthly fee per number. The following table shows the units and minimum increments for each resource.

| Resource type | Unit | Minimum increment |
| --- | --- | --- |
| Inbound call time | Seconds | 1 second |
| Number rental | Monthly rental | 1 number |

## Invoices

LiveKit Cloud invoices are issued at the end of each month. The invoice total is based on resource consumption and the project's selected plan. No invoice is issued for projects with no amount due.

### Workspace billing (Enterprise)

Enterprise customers receive one invoice per workspace at the end of each month, billed for aggregate resource consumption across all projects in the workspace. Workspace admins can download past invoices on the [workspace billing page](https://cloud.livekit.io/projects/p_/settings/workspace/billing).

### Downloading invoices

Past monthly invoices are available on the project's [billing page](https://cloud.livekit.io/projects/p_/billing) for project admins. Click the **View Invoices** link in the **Statements** section to download the invoice.
