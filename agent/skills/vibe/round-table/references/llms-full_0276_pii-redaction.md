
## PII redaction

## Overview

PII redaction removes personally identifiable information (PII) from agent session data before that data is stored in LiveKit Cloud. Each transcript is scanned by an LLM and PII is redacted from the transcript, audio, and telemetry.

> 🔥 **Data outside LiveKit Cloud isn't redacted**
> 
> Redaction applies to session data stored in LiveKit Cloud. Data your agent collects on its own, such as `session.history` or [LiveKit Egress recordings](https://docs.livekit.io/testing/observability/recording.md), still contains raw PII. To remove content attributes from traces you send to your own OpenTelemetry backend, see [Strip PII from exported traces](https://docs.livekit.io/testing/observability/tracing.md#strip-pii). For details, see [Coverage and accuracy](#coverage).

Redaction is a project-level setting that applies to every session in the project once [turned on](#enable). It's included with agent observability at no additional cost, with no separate plan requirement or metering, and is off by default for every project. When redaction is turned on, LiveKit Cloud detects PII and redacts it from the following:

- Session transcripts
- Session audio
- Dashboard transcript
- Telemetry

> ℹ️ **LiveKit Cloud only**
> 
> PII redaction is part of [agent observability](https://docs.livekit.io/testing/observability/insights.md) and is available only for LiveKit Cloud projects. It works for agents deployed to LiveKit Cloud and for self-hosted agents that connect to LiveKit Cloud media servers. It isn't supported with self-hosted media servers or fully self-hosted deployments.

## How detection works

LiveKit Cloud scans each transcript with an LLM through the LiveKit inference gateway and redacts detected PII. The detection models run with [zero data retention](https://docs.livekit.io/agents/models/inference.md#zero-data-retention): providers don't retain or train on the transcript content sent for detection. It automatically falls back through a chain of alternate models if the primary model is unavailable. If all models fail, the session recording upload is rejected with a retryable error, and no unredacted content is stored for projects with redaction turned on.

Redaction runs during recording upload after the session ends and doesn't affect live sessions.

> 🔥 **Redaction is best effort**
> 
> Model-based detection substantially reduces PII exposure but doesn't guarantee complete removal. Redaction is not a replacement for handling sensitive data carefully in your own app.

## Turn on PII redaction

> 🔥 **Requires Agents SDK 1.8.0 or later**
> 
> PII redaction requires Python SDK 1.8.0 or later or Node.js SDK 1.8.0 or later. Earlier versions don't tag content for redaction or strip PII from telemetry, so sessions from those agents aren't fully redacted even when the project setting is on. Upgrade every agent in the project before you rely on redaction.

Turn on redaction per project in the **PII redaction** section of your [**Observability settings**](https://cloud.livekit.io/projects/p_/settings/observability) page.

After you set the switch to **On** for PII redaction, the default [categories](#categories) are automatically selected. You can customize the selections to redact more or fewer categories.

> 💡 **Turning off redaction**
> 
> To stop redacting, set the **PII redaction** switch to **Off** rather than deselecting all categories.

If you turn off redaction after it's been turned on, the stored category selection is kept. When you turn redaction back on, it restores the previous selection.

> ℹ️ **Override redaction per session**
> 
> Redaction is a project-level setting, but you can also turn it on for a single session without changing the project setting, using the `record: { redaction: true }` option on `AgentSession.start()`. This is useful for previewing redaction before you enable it project-wide. See [Session recording options](https://docs.livekit.io/reference/agents/session-recording-options.md).

## Redaction categories

LiveKit Cloud recognizes 41 PII categories across 10 groups. By default, 36 are turned on. The other five — `date`, `language`, `organization`, `political_affiliation`, and `religion` — are off by default and must be explicitly turned on. These categories are excluded by default because they generally pose less risk when retained, and redacting them can remove content you want to keep. For example, redacting `organization` masks your own company or brand name, and redacting `date` removes scheduling context such as appointment times, so these categories are left to your discretion.

Some categories include more specific subtypes. For example, `name` includes `name_given` and `name_family`, and `location` includes `location_address`, `location_city`, `location_state`, `location_country`, `location_zip`, and `location_coordinate`. The detection model might tag a span with either the parent category or one of its subtypes, so custom selections should include both the parent category and all of its subtypes.

| Group | Categories | In default set |
| --- | --- | --- |
| Name | `name`, `name_given`, `name_family` | All |
| Contact | `email_address`, `phone_number` | All |
| Demographics | `age`, `dob`, `education_level`, `occupation`, `origin`, `language`, `political_affiliation`, `religion` | All except `language`, `political_affiliation`, `religion` |
| Credentials | `username`, `password` | All |
| Network | `url`, `ip_address` | All |
| Organization | `organization` | None |
| Financial | `bank_account`, `routing_number`, `swift_code`, `credit_card`, `credit_card_expiration`, `cvv` | All |
| Location | `location`, `location_address`, `location_city`, `location_state`, `location_country`, `location_zip`, `location_coordinate` | All |
| Date | `date` | None |
| Identifiers | `account_number`, `driver_license`, `government_id`, `passport_number`, `ssn`, `license_plate`, `vehicle_id`, `healthcare_number`, `numerical_pii` | All |

## How redacted content is represented

Redaction changes how session data is stored, displayed in [Agent insights](https://docs.livekit.io/testing/observability/insights.md), and exported through telemetry. The representation depends on the data path.

### Session transcripts

Detected PII spans in the chat history are replaced with self-closing markers, `<redaction type="..."/>`, before the recording is saved to storage. The `type` is the detected PII category, for example, `<redaction type="email_address"/>`. In [Agent insights](https://docs.livekit.io/testing/observability/insights.md), these markers appear as redaction bars labeled with the PII type rather than as raw markup.

If an assistant transcript contains expressive TTS markup (LiveKit's `<expr>` tags), redaction preserves the markup structure and removes only the PII in the spoken text.

### Session audio

Audio segments replace redacted content with a beep tone. The waveform shown in the dashboard is generated from the redacted audio.

### Dashboard transcript

Only the redacted version of the transcript is available in [Agent insights](https://docs.livekit.io/testing/observability/insights.md). Raw transcript content is never displayed or stored for projects with redaction turned on.

### Telemetry

OpenTelemetry (OTLP) logs and traces have two kinds of attributes removed: those tagged as PII (any attribute key with a `pii` segment, such as `lk.pii.chat_ctx`) and the GenAI content attributes that hold conversation text (`content` and `tool_calls`). Structural metadata such as token counts, durations, model names, and roles is kept.

These attributes and log fields are named with a `pii` segment so the collector can identify them. For the full list, see [Content attributes](https://docs.livekit.io/testing/observability/tracing.md#content-attributes).

The SDK removes these attributes in-process before export. When redaction is turned on, the same attributes are also removed from traces sent to your own OpenTelemetry backend. To remove the attributes from traces sent to your own backend without turning on redaction, use the `allow_pii` option. See [Strip PII from exported traces](https://docs.livekit.io/testing/observability/tracing.md#strip-pii).

### Exceptions

When redaction is active, the SDK suppresses exception detail before it leaves the process, because exception messages often quote the input that caused the failure. The exception type is retained, so you can still identify the failure:

- **On spans:** `exception.message` is set to `exception details redacted`, and no stack trace is recorded.
- **On logs:** `exception.message` is replaced the same way, and `exception.stacktrace` is dropped from the record.

By default, the SDK redacts exceptions whenever redaction is in effect for the session, whether that comes from the project setting or from a per-session `record.redaction` override. To decide per call instead, pass `redacted` to `record_exception()` (Python) or `telemetry.recordException()` (Node.js). This parameter takes precedence over the session setting. Set it to true to redact the exception in a session that isn't redacted, or to false to record the full message and stack trace in a session that is redacted.

## Tag your own attributes

To have your own content-bearing attributes redacted, include a `pii` segment in the key, in the form `lk.pii.<name>`. This works for both span attributes and structured log fields.

> 🔥 **Only keys are redactable**
> 
> The collector recognizes the `pii` segment only in attribute and log field keys. Content placed in a span name, an event name, or a log message body can't be redacted. Pass user data as an attribute value or log field value instead of interpolating it into any of them.

## Considerations

Keep the following behaviors and limitations in mind before you turn on PII redaction and rely on it.

### Coverage and accuracy

Redaction reduces PII exposure, but it has limits on how accurate it is and on what it covers:

- **Best-effort detection.** Redaction is LLM-based and substantially reduces PII exposure, but it doesn't guarantee complete removal.
- **Accuracy varies by language.** Detection runs on transcripts in any language. LiveKit tests accuracy in English, French, German, Hindi, Italian, Portuguese, Spanish, and Turkish. Other languages can have lower accuracy.
- **Redaction applies only to new sessions.** Redaction affects only sessions recorded after you turn it on. Recordings already stored in LiveKit Cloud aren't redacted retroactively.
- **Covered data paths.** Redaction covers the session recording chat history and audio, the dashboard transcript, and OTLP log and trace attributes. In telemetry, PII-flagged and LLM message-content attributes (raw dialogue) are dropped entirely rather than redacted span by span.
- **Only data stored in LiveKit Cloud is redacted.** Redaction runs in LiveKit Cloud during recording upload, so it doesn't cover data your agent collects on its own. Raw PII can still be present in [data you collect locally](https://docs.livekit.io/testing/observability/data.md) (such as `session.history` or [session reports](https://docs.livekit.io/testing/observability/data.md#session-reports)) and in [recordings written to your own storage](https://docs.livekit.io/testing/observability/recording.md) with LiveKit Egress. When redaction is turned on, the SDK removes PII attributes from OTLP traces you [export to your own backend](https://docs.livekit.io/testing/observability/tracing.md). See [Strip PII from exported traces](https://docs.livekit.io/testing/observability/tracing.md#strip-pii).

> 🔥 **Some identifiers are never redacted**
> 
> Redaction cleans transcript, audio, and telemetry content, but it doesn't sanitize identifiers such as participant identity and room name. These are recorded in logs and traces throughout LiveKit and aren't redacted. Do not put PII in these fields. For details, see [Access tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md).

### Requirements

Some redaction behavior depends on session recording and your SDK version:

- **Redaction requires Agents SDK 1.8.0 or later.** Python SDK 1.8.0 and Node.js SDK 1.8.0 tag content-bearing attributes for redaction and strip PII from telemetry in-process. Sessions from earlier SDK versions aren't fully redacted.
- **Dashboard transcript requires session recording.** For projects with redaction turned on, the dashboard transcript is generated from the redacted session recording. If [session recording](https://docs.livekit.io/reference/agents/session-recording-options.md) is turned off or the recording upload doesn't complete, no transcript is generated for that session.
- **Audio redaction requires the transcript.** Redacting audio depends on the session transcript to locate spoken PII. If a project has redaction turned on and a session records audio without the transcript, the client raises an error. Keep transcript recording enabled whenever you record audio.
- **Audio redaction requires timing metadata.** Muting redacted audio relies on speaking timestamps in the session recording, provided by Python SDK 1.3.1 or later and Node.js SDK 1.0.38 or later. On older versions, redacted turns have their text redacted but their audio left unchanged.
- **Audio redaction doesn't support realtime models.** [Realtime models](https://docs.livekit.io/agents/models/realtime.md) don't produce accurate timestamps for user transcripts, so LiveKit Cloud can't locate spoken PII in the audio. To use redaction with a realtime model, turn off [audio recording](https://docs.livekit.io/reference/agents/session-recording-options.md) for the session. Transcript redaction still applies.

### Performance and reliability

Redaction adds time to recording uploads and fails safe if detection can't complete:

- **Added upload latency.** Detection runs synchronously during recording upload and can add a few seconds to a few minutes, depending on the transcript length. Live sessions are unaffected.
- **Fail-closed.** If detection fails after all model fallbacks, the upload is rejected with a retryable error, and no unredacted content is stored.

## Additional resources

- **[Agent insights](https://docs.livekit.io/testing/observability/insights.md)**: View transcripts, traces, logs, and audio recordings in LiveKit Cloud.

- **[Data hooks](https://docs.livekit.io/testing/observability/data.md)**: Collect metrics, session reports, and recordings within the Agents SDK.

- **[Zero data retention](https://docs.livekit.io/agents/models/inference.md#zero-data-retention)**: Model providers don't retain or train on data sent through LiveKit Inference.
