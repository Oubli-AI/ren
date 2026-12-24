
## Quotas and limits

## Overview

LiveKit Cloud applies **quotas** to each project, which are limits on concurrency, request rates, session durations, and other per-project operations. When a quota is reached, new operations of that kind fail until conditions allow them again (closing an existing session, waiting for the rate limit window to reset, or deleting an existing item). Most features are also **metered**: you're billed per unit of consumption, with an included monthly allowance on each plan. Higher-tier plans receive higher limits and larger allowances.

Limits serve different purposes across the platform. Concurrency and rate limits keep the platform stable under load. Time and size limits cap individual sessions, recordings, and uploads so a single workload can't consume the platform indefinitely. Per-plan limits on features like custom voices and observability retention reflect what's included with each plan tier.

For projects on the free Build plan, the included allowance acts as a hard cap. After you exceed it, new requests fail rather than incurring overage charges. Free projects also share allowances and limits across all of a user's free projects, so creating additional projects doesn't increase the total. The turn detection and adaptive interruption models are the exception. Their development allowances and limits apply to each project. Included allowances reset on the first day of each calendar month and don't roll over.

You can view the current limits and usage for your project at any time on the [Usage and limits](https://cloud.livekit.io/projects/p_/settings/quotas) page in your LiveKit Cloud project settings. Refer to the latest [pricing page](https://livekit.com/pricing) for current numbers on each plan. Enterprise customers can negotiate [an Enterprise plan](#enterprise-plans) with significantly higher limits in exchange for an annual commitment.

> ℹ️ **Workspace quotas (Enterprise)**
> 
> On the Enterprise plan, quotas are managed at the workspace level.

## WebRTC transport

LiveKit Cloud transports realtime media between participants using WebRTC. The [Ingress](https://docs.livekit.io/transport/media/ingress-egress/ingress.md) and [Egress](https://docs.livekit.io/transport/media/ingress-egress/egress.md) services let you push external streams into a room or record and forward streams out. The following limits apply to these services.

### Concurrency limits

The following table shows the default concurrency limits on the Build plan.

| Type | Definition | Free limit |
| --- | --- | --- |
| Participant | Total number of connected agents and end-users across all [rooms](https://docs.livekit.io/intro/basics/rooms-participants-tracks.md). | 100 participants |
| Ingress request | An RTMP or WHIP [ingress](https://docs.livekit.io/transport/media/ingress-egress/ingress.md) for as long as it exists, whether or not a stream is connected. A URL ingress counts only while it's running. | 2 requests |
| Egress request | An active [egress](https://docs.livekit.io/transport/media/ingress-egress/egress.md) of any type, from when it starts until it ends. | 2 requests |

When a project reaches its Ingress request limit, `CreateIngress` fails with a `total ingress object limit exceeded` error. An ingress that's [disabled](https://docs.livekit.io/reference/other/ingress/api.md#ingressinfo) still counts toward the limit. To free up capacity, delete RTMP and WHIP ingresses you no longer use.

### Media subscription limits

Each active participant can only subscribe to a limited number of individual media tracks at once. The following table shows the default limits for all plan types.

| Track type | Limit |
| --- | --- |
| Video | 100 |
| Audio | 100 |

For high volume video use cases, consider using pagination and [selective subscriptions](https://docs.livekit.io/transport/media/subscribe.md#selective-subscription) to keep the number of subscriptions within these limits.

### Egress time limits

The LiveKit Cloud [Egress service](https://docs.livekit.io/transport/media/ingress-egress/egress.md) has time limits, which vary based on the output type. The following table shows the default limits for all plan types.

| Egress output | Time limit |
| --- | --- |
| File output (MP4, OGG, WebM) | 3 hours |
| HLS segments | 12 hours |
| HLS/RTMP streaming | 12 hours |
| Raw single stream (track) | 12 hours |

When these time limits are reached, any active egress ends with a `LIMIT_REACHED` status. The recorded data, however, is still sent to your configured output destinations.

You can listen for this status change using the `egress_ended` [webhook](https://docs.livekit.io/intro/basics/rooms-participants-tracks/webhooks-events.md).

## LiveKit Inference

[LiveKit Inference](https://docs.livekit.io/agents/models.md) provides STT, TTS, LLM, and realtime models, along with the multimodal turn detection and adaptive interruption handling models. STT, TTS, and realtime models run over persistent WebSocket connections, while LLM is exposed as a stateless HTTP API. Each model type has its own kind of limit.

LiveKit Inference sets STT, TTS, LLM, and realtime limits for each model, so usage of one model doesn't count toward the limits of another. For example, connections to one STT model don't count toward the limit for a different STT model. On each plan, every model of the same type starts with the same default limit. The [Usage and limits](https://cloud.livekit.io/projects/p_/settings/quotas) page in your project settings shows the limit and peak usage for each STT, TTS, and LLM model. On the Build plan, all models still draw from the same monthly [inference credits](#metered-resources).

### STT and TTS concurrency limits

Each STT and TTS model in LiveKit Inference has its own concurrency limit. The following table shows the default for each model on the Build plan.

| Type | Definition | Free limit |
| --- | --- | --- |
| LiveKit Inference STT | Active connections to a LiveKit Inference [STT model](https://docs.livekit.io/agents/models/stt.md). | 5 connections per model |
| LiveKit Inference TTS | Active connections to a LiveKit Inference [TTS model](https://docs.livekit.io/agents/models/tts.md). | 5 connections per model |

On the Ship and Scale plans, the defaults are 20 and 50 connections per model.

Deepgram Nova-3 in [multilingual mode](https://docs.livekit.io/agents/models/stt/deepgram.md#multilingual) (`deepgram/nova-3:multi`, or with the language set to `multi`) counts toward the `deepgram/nova-3` limit, even though it's billed as a separate model. To raise the limit for multilingual Nova-3, [request an increase](#requesting-limit-increases) for `deepgram/nova-3`, not for the separate multilingual row on the **Usage and limits** page.

### LLM rate limits

Because applications vary in their request rate and token usage, each LLM has two rate limits instead of a single concurrency cap: requests per minute (RPM) and tokens per minute (TPM). Both are enforced in a sliding 60-second window. If either is reached, new requests fail. The goal is to support the same effective concurrency as STT and TTS.

The following table shows the default rate limits for each model on the Build plan.

| Limit type | Definition | Free limit |
| --- | --- | --- |
| LLM requests | Individual requests to a LiveKit Inference [LLM](https://docs.livekit.io/agents/models/llm.md), including [tool responses](https://docs.livekit.io/agents/logic/tools.md) and [preemptive generations](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation). | 100 requests per minute per model |
| LLM tokens | Input and output tokens used in requests to a LiveKit Inference [LLM](https://docs.livekit.io/agents/models/llm.md), including [tool responses](https://docs.livekit.io/agents/logic/tools.md) and [preemptive generations](https://docs.livekit.io/agents/multimodality/audio.md#preemptive-generation). | 600,000 tokens per minute per model |

On the Ship plan, the defaults are 400 requests and 2.4 million tokens per minute for each model. On the Scale plan, they're 1,000 requests and 6 million tokens per minute.

For background workloads such as evaluation suites or load tests, tag Chat Completions requests as [low priority](https://docs.livekit.io/agents/models/inference.md#low-priority-requests). Low-priority requests share the same requests-per-minute and tokens-per-minute limits as other requests to that model. LiveKit Inference begins pacing them once usage exceeds 75% of either limit. The remaining 25% stays available for interactive voice traffic.

### Realtime concurrency limits

Each realtime session holds a persistent connection to LiveKit Inference, so each realtime model has its own concurrency limit, like STT and TTS. Realtime usage also counts toward your monthly [inference credits](#metered-resources). The following table shows the default for each model on the Build plan.

| Type | Definition | Free limit |
| --- | --- | --- |
| LiveKit Inference realtime | Active sessions with LiveKit Inference [realtime models](https://docs.livekit.io/agents/models/realtime.md#inference). | 5 sessions per model |

On the Ship and Scale plans, the defaults are 20 and 50 sessions per model.

### Multimodal turn detection

The full [turn detector model](https://docs.livekit.io/agents/logic/turns/turn-detector.md) (`v1`) runs on LiveKit Inference. Usage is included at no extra cost for agents deployed to LiveKit Cloud.

Each project includes a development allowance of 7,500 requests per month for testing self-hosted agents, which are agents you run on your own infrastructure instead of deploying to LiveKit Cloud, including agents running locally in dev mode. Usage from agents deployed to LiveKit Cloud doesn't count toward the allowance. A request is one turn detector prediction. The agent requests a prediction each time the user pauses for 200 ms or longer, so a single turn can include several requests. A request still counts if the user resumes speaking before the prediction returns.

On the Build plan, when the development allowance is used up, LiveKit Inference rejects requests to the model. To keep using the full model, upgrade to the Ship or Scale plan.

On the Ship and Scale plans, usage beyond the allowance is billed per request. Requests aren't blocked at the allowance, so the **Usage and limits** page in your project settings shows the monthly requests as **No limit**. To learn more, see [Metered resources](#metered-resources).

On the Enterprise plan, usage and limits follow your contract.

By default, if LiveKit Inference is unavailable or the project reaches its usage limit, the session [falls back](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-fallback) to the local `v1-mini` model.

### Adaptive interruption handling

The [adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md) model runs on LiveKit Inference. Usage is included at no extra cost for agents deployed to LiveKit Cloud. Self-hosted agents follow the same rules as [multimodal turn detection](#audio-turn-detection), with a development allowance of 40,000 requests per month. A request is one check of overlapping speech, and by default the agent sends one every 100 ms while the user speaks over the agent. To learn more, see [Metered resources](#metered-resources).

If LiveKit Inference is unavailable or the project reaches its usage limit, the session falls back to VAD-based interruption detection.

### Turn detection and interruption limits

Self-hosted agents also have limits on concurrent connections and requests per minute for each model. Both models have the same limits, and usage of each model is counted separately. Agents deployed to LiveKit Cloud aren't subject to these limits, and instead count toward the [agent session concurrency](#agent-session-concurrency) limit.

To estimate how many requests your agent sends, check each session's [usage data](https://docs.livekit.io/testing/observability/data.md#session-usage), which also appears in [Agent insights](https://docs.livekit.io/testing/observability/insights.md) in LiveKit Cloud.

On the Build plan, these limits are fixed. To raise them, upgrade to the Ship or Scale plan.

On the Ship and Scale plans, these limits are dynamic (shown as **Dynamic limit** on the **Usage and limits** page) and scale automatically with the number of participants connected to rooms in the project. For questions about these limits, [contact LiveKit Support](https://cloud.livekit.io).

On the Enterprise plan, these limits follow your contract.

### Custom voice limits

[Custom voices](https://docs.livekit.io/agents/models/tts/custom-voices.md) availability and limits vary by plan. The following table shows which operations are available on each plan and how many voice clones a project can create on each provider per month.

| Operation | Build (free) | Ship | Scale | Enterprise |
| --- | --- | --- | --- | --- |
| View voices | Yes | Yes | Yes | Yes |
| Delete voice | Yes | Yes | Yes | Yes |
| Create clone | No | Yes (20 for Cartesia, 50 each for Inworld, Fish Audio, and Gradium) | Yes (50 per provider) | Yes (50 per provider, or as set in your contract) |
| Re-clone to provider | No | Yes | Yes | Yes |
| Use voice clone (TTS) | No | Yes | Yes | Yes |

> ℹ️ **Voice clone limits**
> 
> Limits reset on the first day of each month (UTC). Each new clone counts once for every provider it's cloned to, and deleting a clone doesn't lower the count. When every provider is at its limit, creating a clone fails with HTTP 403.
> 
> View and delete operations are available on the Build plan so that users who downgrade from a paid plan can still manage their existing voices.

Usage of voice clones for TTS synthesis is billed at standard [LiveKit Inference TTS rates](https://livekit.com/pricing/inference#tts), the same as any other voice.

## Agent deployment

Agents [deployed](https://docs.livekit.io/deploy/agents.md) to LiveKit Cloud are subject to concurrency limits, a build-size limit on each deployment, and cold-start delays on the Build plan.

### Agent session concurrency

An [agent session](https://docs.livekit.io/deploy/agents.md) is an actively connected agent running on LiveKit Cloud. Build plan projects can run up to 5 agent sessions concurrently.

### Build context size

The build context uploaded during `lk agent deploy` has a maximum size of 1 GB. Use `.dockerignore` or `.gitignore` to exclude unnecessary files. To learn more, see [Builds and Dockerfiles](https://docs.livekit.io/deploy/agents/builds.md#size-limit).

### Agent cold starts

Projects on the Build plan might have their deployed agents shut down after all active sessions end. The agent automatically starts again when a new session begins. This can cause up to 10 to 20 seconds of delay before the agent joins the room.

## Agent observability

Agents continuously stream observability events while connected to a session. Audio recordings are collected locally, and uploaded after the session ends.

### Event and audio rate limits

The following table shows the limits placed on the volume of observability events and recordings produced across all sessions, per minute.

| Limit type | Definition | Free limit |
| --- | --- | --- |
| Agent observability events | Individual transcripts, observations, and logs streamed to LiveKit Cloud. | 1,000 events per minute |
| Agent audio recordings | Audio session recordings collected locally and uploaded to LiveKit Cloud. | 5 minutes of audio per minute |

### Retention window

In addition to the preceding rate limits, all agent observability data is subject to a **30-day retention window**. To learn more, see the [agent observability guide](https://docs.livekit.io/testing/observability/insights.md#retention-window).

## Agent simulations

[Agent Simulations](https://docs.livekit.io/testing/simulations.md) run on LiveKit Cloud and are metered by turn, with text and audio turns tracked separately. On the Build plan, each month includes 350 text turns and 60 audio turns. When either allowance is used up, new simulation runs of that type fail.

Simulations also have [concurrency limits](https://docs.livekit.io/testing/simulations.md) for each run and each project.

## Telephony

Each project has a limit on how many local [LiveKit Phone Numbers](https://docs.livekit.io/telephony/start/phone-numbers.md) it can rent at one time. Only active numbers count toward the limit, so releasing a number frees capacity for a new one. When a project reaches this limit, renting another number fails.

Projects on the Ship plan can rent up to 100 local numbers, and projects on the Scale plan up to 300. To request an increase, projects on the Scale plan can [contact LiveKit Support](https://cloud.livekit.io). Increases aren't available for Build and Ship plans. To learn more about LiveKit Cloud plans, see the [pricing](https://livekit.com/pricing) page.

This limit covers only the numbers you rent from LiveKit. Third-party [SIP](https://docs.livekit.io/telephony.md) trunks bill by the minute instead. To learn more, see [Metered resources](#metered-resources).

## API rate limits

All projects have a [Server API](https://docs.livekit.io/reference/other/roomservice-api.md) rate limit of 1,000 requests per minute. This applies to requests such as to the `RoomService` or `EgressService`, not to SDK methods like joining a room or sending data packets. Requests to [LiveKit Inference](https://docs.livekit.io/agents/models.md#inference) have their [own rate limits](#livekit-inference).

The [LiveKit Cloud API](https://docs.livekit.io/reference/api.md) has a separate rate limit for each project, which depends on the plan. To learn more, see [Rate limits](https://docs.livekit.io/reference/api.md#rate-limits).

## Requesting limit increases

Limits on the Build plan are fixed. To raise them, upgrade your plan.

On the Ship plan, you can request an increase for some LiveKit Inference STT and TTS models on the [Usage and limits](https://cloud.livekit.io/projects/p_/settings/quotas) page in your project settings, up to the maximum shown for each model. To raise other limits, upgrade to the Scale plan.

On the Scale plan, you can request an increase for specific limits on the same page.

LiveKit reviews each request and notifies you by email. Enterprise customers can raise the [turn detection and interruption limits](#turn-taking-concurrency) by contacting their LiveKit account team.

## Metered resources

Most features of LiveKit Cloud are metered, which means you're billed by the unit of resource you consume. Every plan ships with an **included monthly allowance** for each metered resource. On paid plans, usage beyond the included allowance is billed incrementally at the plan's published rate. On the free Build plan, the included allowance is a hard cap and new requests fail after it's exceeded.

The following table defines each metered resource and shows the included allowance on the free Build plan.

| Resource | Definition | Free allowance |
| --- | --- | --- |
| Agent session minutes | Active time that an agent [deployed](https://docs.livekit.io/deploy/agents.md) to LiveKit Cloud is connected to a WebRTC or Telephony session. | 1,000 minutes |
| Agent observability events | Individual transcripts, observations, and logs in agent observability. | 100,000 events |
| Agent audio recordings | Audio session recordings for agent observability. | 1,000 minutes |
| LiveKit Inference | Aggregated usage for all LiveKit Inference [models](https://docs.livekit.io/agents/models.md), at current [pricing](https://livekit.com/pricing/inference). | $2.50 |
| Multimodal turn detection requests | Predictions from the full [turn detector model](#audio-turn-detection) for self-hosted agents. On the Ship and Scale plans, billed at $0.50 per 1,000 requests beyond the allowance. | 7,500 requests |
| Adaptive interruption requests | Overlapping speech checks from the [adaptive interruption handling](#adaptive-interruption-handling) model for self-hosted agents. On the Ship and Scale plans, billed at $1.20 per 1,000 requests beyond the allowance. | 40,000 requests |
| US local number rental | Monthly rental for a LiveKit Phone Number. | 1 number |
| US local inbound minutes | Inbound minutes to a US local number. | 50 minutes |
| US toll-free number rental | Monthly rental for a toll-free LiveKit Phone Number. | 0 numbers |
| US toll-free inbound minutes | Inbound minutes to a US toll-free number. | 0 minutes |
| Third-party SIP minutes | Time that a single caller is connected to LiveKit Cloud via a third-party [SIP](https://docs.livekit.io/telephony.md) trunk. | 1,000 minutes |
| WebRTC participant minutes | Time that a single user is connected to LiveKit Cloud via a [LiveKit SDK](https://docs.livekit.io/intro/basics/connect.md). | 5,000 minutes |
| Downstream data transfer GB | The total data transferred out of LiveKit Cloud during a session, including [media tracks](https://docs.livekit.io/transport/media.md) and [data packets](https://docs.livekit.io/transport/data.md). | 50 GB |
| Transcode minutes | Time spent transcoding an incoming stream with the [Ingress service](https://docs.livekit.io/transport/media/ingress-egress/ingress.md) or a composite stream with the [Egress service](https://docs.livekit.io/transport/media/ingress-egress/egress.md). | 60 minutes |
| Track egress minutes | Time spent exporting a single track with the [Egress service](https://docs.livekit.io/transport/media/ingress-egress/egress/track.md). | 60 minutes |

> 💡 **Inference credits**
> 
> The monthly included allowance for LiveKit Inference is expressed in **credits**, measured in USD. These credits can be used for any combination of supported [models](https://docs.livekit.io/agents/models.md). Unused credits don't roll over to the next month.

## Enterprise plans

Enterprise plans can be configured with custom limits well above the published Build, Ship, and Scale numbers. They come with an annual commitment so that LiveKit can provision the necessary capacity in advance. [Contact the sales team](https://livekit.io/contact-sales) with your project details.
