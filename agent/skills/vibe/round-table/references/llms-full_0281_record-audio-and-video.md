
## Record audio and video

## Overview

Audio recordings are automatically collected and uploaded to LiveKit Cloud for each session. The recordings have [noise cancellation](https://docs.livekit.io/transport/media/noise-cancellation.md) applied if your agent uses it, and PII redacted if you have redaction enabled. They are available for playback on the [Agent insights](https://docs.livekit.io/testing/observability/insights.md) tab for the session.

To save a recording, select **Download data** on the session in the LiveKit Cloud dashboard. The download includes the audio and the rest of the session data. To learn more, see [Download a session](https://docs.livekit.io/testing/observability/insights.md#download-data).

If you need more fine-grained control over audio recordings and don't require noise cancellation, or want to record both audio and video, use [LiveKit Egress](https://docs.livekit.io/transport/media/ingress-egress/egress.md) to capture audio and video directly to your storage provider. The simplest pattern is to start a [room composite recorder](https://docs.livekit.io/transport/media/ingress-egress/egress/composite-recording.md) when your agent joins the room. For code samples, see [Egress examples](https://docs.livekit.io/reference/other/egress/examples.md).

Agent insights audio and Egress recordings come from separate pipelines. To learn more, see [Agent insights audio compared to LiveKit Egress](https://docs.livekit.io/testing/observability/insights.md#audio-vs-egress).

## Additional resources

Related topics for capturing and reviewing session media.

- **[Build your own observability](https://docs.livekit.io/testing/observability/build.md)**: Collect session data with the Agents SDK or LiveKit Egress and send it to systems you run.

- **[Egress overview](https://docs.livekit.io/transport/media/ingress-egress/egress.md)**: Every recording and streaming option LiveKit Egress supports.

- **[Agent insights](https://docs.livekit.io/testing/observability/insights.md)**: Play back the audio LiveKit Cloud records for each session.

---

### Reference

---

## LiveKit CLI

Inlined earlier as [LiveKit CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md).
