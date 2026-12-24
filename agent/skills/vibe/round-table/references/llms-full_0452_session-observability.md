
## Session observability

## Overview

The session observability endpoints return the details of a single session, including its transcript, agent logs, trace spans, metrics, eval results and labels, and a download URL for the recording. To find a session, see [Sessions](https://docs.livekit.io/reference/api/projects/sessions.md).

Every endpoint here needs the Admin role on the project.

> 🔥 **Session data contains personally identifiable information**
> 
> Transcripts, recordings, and logs can contain personally identifiable information (PII) about the people who talk to your agent. Use this data only for the task at hand. Don't copy it into other tools or share it.

Transcripts, traces, metrics, and recordings exist only for sessions that run while user data recording is on. New projects have it on by default. To turn it off, set `enableUserDataRecording` to `false` when you [create the project](https://docs.livekit.io/reference/api/projects.md#create-project), or [update the project](https://docs.livekit.io/reference/api/projects.md#update-project).

When recording is off and no data exists, a request returns `400` with an `ObservabilityDisabled` detail that links to the project setting. Turning recording off doesn't delete data that's already recorded.

[Session logs](#get-session-logs) follow a different rule. LiveKit keeps agent logs while `enableHostedAgentLogs` is on, even when user data recording is off. When the project has no value for `enableHostedAgentLogs`, it uses the value of `enableUserDataRecording`. When both settings are off, a session logs request returns `400` with an `ObservabilityDisabled` detail, also for logs that LiveKit kept earlier.

Agents export session data during the session and for a short time after it ends. A read returns the data that exists when it runs, and `dataStatus.state` tells you if more data can still arrive:

- `DATA_STATE_SESSION_ACTIVE`: the session is active, and its agents can export more data.
- `DATA_STATE_SETTLING`: the session ended less than 2 minutes ago, and an agent joined it. More data can still arrive. Read again after `dataStatus.retryAfterSeconds`.
- `DATA_STATE_SETTLED`: the session ended 2 minutes ago or more, or no agent joined it. LiveKit expects no more data. The data can still be incomplete, for example when an agent didn't export all of it.

While the session is active or settling, a [recording URL](#get-session-recording-url) request for a recording that doesn't exist yet returns an empty `url`. After that, it returns `404`.

By default, LiveKit deletes the transcript, logs, traces, metrics, and recording of a session 30 days after the session ends. The session itself stays in the [session list](https://docs.livekit.io/reference/api/projects/sessions.md) after that, without this data. To learn more, see [Retention window](https://docs.livekit.io/testing/observability/insights.md#retention-window).

The transcript text can differ from what the dashboard shows:

- An agent turn can include text-to-speech markup, such as `<expr type="expression" label="happy"/>`. These endpoints return the markup as text. The dashboard shows each markup tag as a delivery cue instead.
- A project with personally identifiable information (PII) redaction publishes the transcript only after it redacts the recording, so the transcript takes longer to appear. A redacted message includes `"redacted": true`, with each removed value replaced by a `<redaction type="..."/>` marker.

To call these endpoints from the CLI, use the `lk analytics session` commands, for example `lk analytics session transcript SESSION_ID`.

## Get session transcript

`GET /v0/projects/{projectId}/sessions/{sessionId}/transcript`

Returns the conversation of a session as ordered transcript items. The items are messages, tool calls and results, agent handoffs, and agent configuration changes. It is the conversation that the transcript on the dashboard shows.

The agent exports its transcript when the session ends. There is a delay before you can read it, and the length of the delay is not fixed. On a project with PII redaction, you can read it only after LiveKit redacts the session recording. Thus, an `ACTIVE` session returns the items that exist, usually none, with no error. Read it again after the session ends. An unknown session returns `NotFound`.

Returns a list of [TranscriptItem](#transcript-item) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Other response fields**

- **`skippedRecords`** _(integer)_: The number of records in this page that the API cannot read as transcript items, and does not return. For example, a record of an item type that the API does not know. Zero when the page is complete.

- **`dataStatus`** _(DataStatus)_: The data status of the session transcript: whether more of it can still arrive.

To learn more, see [DataStatus](#data-status).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/transcript" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "item_f427976e3539",
      "timestamp": "2026-01-15T01:38:58.212Z",
      "message": {
        "role": "ROLE_USER",
        "text": "Hi, I'm checking on order 48213. It still says processing.",
        "interrupted": false,
        "redacted": false,
        "transcriptConfidence": 0.94,
        "startedSpeakingAt": "2026-01-15T01:38:58.212Z",
        "stoppedSpeakingAt": "2026-01-15T01:39:01.405Z",
        "transcriptionDelayMs": 212.4,
        "endOfTurnDelayMs": 528.9,
        "onUserTurnCompletedDelayMs": 3.2
      }
    },
    {
      "id": "item_0cb56594567e",
      "timestamp": "2026-01-15T01:39:02.611Z",
      "message": {
        "role": "ROLE_AGENT",
        "text": "Thanks. Order 48213 shipped this morning and should arrive on Friday.",
        "interrupted": false,
        "redacted": false,
        "startedSpeakingAt": "2026-01-15T01:39:02.611Z",
        "stoppedSpeakingAt": "2026-01-15T01:39:06.807Z",
        "e2eLatencyMs": 1206.3,
        "llmTtftMs": 412.7,
        "ttsTtfbMs": 238.9
      }
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  },
  "skippedRecords": 0,
  "dataStatus": {
    "state": "DATA_STATE_SETTLED",
    "retryAfterSeconds": 0
  }
}

```

## Get session logs

`GET /v0/projects/{projectId}/sessions/{sessionId}/logs`

Returns the log records that the agents of a session exported, in time order. These are the records that the logs panel on the dashboard shows. The chat history is not included, because `GetSessionTranscript` returns it. Evaluation results are included. To get the events of the session, such as participants that join, use `AnalyticsService.ListSessionEvents`.

An `ACTIVE` session returns the records that its agents exported up to now. While you page through the records, an agent can export a record with a time that your pages already passed. For example, in oldest-first order, a record with a time earlier than the cursor position. This read does not return that record. A new read returns it. An unknown session returns `NotFound`. When `enableUserDataRecording` and `enableHostedAgentLogs` are both `false` for the project, the read returns `FailedPrecondition` with an `ObservabilityDisabled` detail.

Returns a list of [LogRecord](#log-record) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`logLevels`** _(Array<LogLevel>)_ (optional): The log levels to return, as the logs filter on the dashboard selects them. For example, only `TRACE` and `FATAL`. Returns only the records at these levels. When empty, returns all records, including records with no level, such as a passed evaluation. `LOG_LEVEL_UNSPECIFIED` returns `InvalidArgument`.

To learn more, see [LogLevel](#log-level).

- **`sortOrder`** _(SortOrder)_ (optional): The sort direction of the timestamps. Defaults to ascending (oldest first).

To learn more, see [SortOrder](https://docs.livekit.io/reference/api/projects/sessions.md#sort-order).

**Other response fields**

- **`dataStatus`** _(DataStatus)_: The data status of the session logs: whether more of them can still arrive.

To learn more, see [DataStatus](#data-status).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/logs" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "f47f38b6-0de6-29a5-9938-4878e4d9b710",
      "timestamp": "2026-01-15T01:39:02.318Z",
      "level": "LOG_LEVEL_INFO",
      "severityText": "INFO",
      "logger": "support-agent",
      "message": "Looked up order 48213",
      "bodyFields": {},
      "attributes": {
        "code.file.path": "/app/src/agent.py",
        "code.function.name": "lookup_order",
        "job_id": "AJ_3kPq8vRtNmXw",
        "room_id": "RM_u52jUOHjoTIF"
      },
      "traceId": "05678c82d9ec6c04939cd5c036a35364",
      "spanId": "0d69aaf02b760616",
      "sessionId": "RM_u52jUOHjoTIF",
      "source": "LOG_SOURCE_AGENT"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  },
  "dataStatus": {
    "state": "DATA_STATE_SETTLED",
    "retryAfterSeconds": 0
  }
}

```

## Get session traces

`GET /v0/projects/{projectId}/sessions/{sessionId}/traces`

Returns the spans that the agents of a session exported, ordered by start time. These are the spans that the trace view on the dashboard shows. Each span names its parent, so you can build the span tree from the pages. The attributes of a span hold the turn and latency fields that the turn view on the dashboard uses, such as `lk.generation_id` and `lk.response.ttft`.

An `ACTIVE` session returns the spans that its agents exported up to now. A span exported after the first page appears only in a new read. The API reads the later pages by offset, so a span exported during your read can move them. Thus, a span can repeat, or a page can skip a span. Remove duplicates by `spanId`. To get a skipped span, read again from the first page. An unknown session returns `NotFound`.

Returns a list of [Span](#span) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Other response fields**

- **`dataStatus`** _(DataStatus)_: The data status of the session spans: whether more of them can still arrive.

To learn more, see [DataStatus](#data-status).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/traces" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "spanId": "7f2933d4842238f7",
      "traceId": "05678c82d9ec6c04939cd5c036a35364",
      "parentSpanId": "0d69aaf02b760616",
      "name": "start_agent_activity",
      "startTime": "2026-01-15T01:38:54.204Z",
      "endTime": "2026-01-15T01:38:54.604Z",
      "kind": "SPAN_KIND_INTERNAL",
      "status": "SPAN_STATUS_OK",
      "statusMessage": "",
      "attributes": {
        "job_id": "AJ_3kPq8vRtNmXw",
        "lk.agent_label": "support_assistant",
        "lk.agent_name": "support-agent",
        "room_id": "RM_u52jUOHjoTIF"
      },
      "events": [
        {
          "timestamp": "2026-01-15T01:38:54.391Z",
          "name": "agent_state_changed",
          "attributes": {
            "new_state": "listening",
            "old_state": "initializing"
          }
        }
      ]
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  },
  "dataStatus": {
    "state": "DATA_STATE_SETTLED",
    "retryAfterSeconds": 0
  }
}

```

## Get session metrics

`GET /v0/projects/{projectId}/sessions/{sessionId}/metrics`

Returns the OpenTelemetry metric points that the agents of a session exported, ordered by time. The points include turn latencies, such as `lk.agents.turn.e2e_latency` and `lk.agents.turn.llm_ttft`, token and duration usage, such as `lk.agents.usage.llm_input_tokens`, and the `gen_ai.*` histograms. They also include the metrics that the agent's own code recorded.

These are the raw metrics that agents export. They do not exactly match the metrics panel on the dashboard, which calculates its values from the transcript and traces. Only an agent that exports OpenTelemetry metrics to LiveKit Cloud has points. An agent whose code installs its own `MeterProvider` exports no metrics to LiveKit Cloud, and its sessions return no points.

Some points do not have the labels that their agent exported. LiveKit Cloud groups the series of a session by their attributes only, and gives each group the name of its first point. This has these results. Several metrics can have one name. For example, the input, output, and cached token counts of an LLM all have the name `lk.agents.usage.llm_input_tokens`. Points of one series with the same time and the same value become one point. When a session has two agents, a point can have the resource attributes of the other agent.

An agent exports its metrics every 30 seconds, and its turn latencies when the session ends. Thus, an `ACTIVE` session returns the points that its agents exported up to now. An unknown session returns `NotFound`. A read filtered by `names` can return no points because no metric has those names. Thus, only a read with no filter returns the `ObservabilityDisabled` error.

Returns a list of [MetricPoint](#metric-point) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`names`** _(Array<string>)_ (optional): The names of the metrics to return, such as `lk.agents.turn.e2e_latency`. Returns only the points of these metrics. Each name must match exactly. When empty, returns all metrics. The maximum is 50 names, each 1 to 256 characters.

**Other response fields**

- **`dataStatus`** _(DataStatus)_: The data status of the session metric points: whether more of them can still arrive.

To learn more, see [DataStatus](#data-status).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/metrics" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "name": "lk.agents.turn.e2e_latency",
      "unit": "s",
      "kind": "METRIC_KIND_HISTOGRAM",
      "startTime": "2026-01-15T01:38:54Z",
      "endTime": "2026-01-15T01:43:12Z",
      "attributes": {
        "job_id": "AJ_3kPq8vRtNmXw",
        "lk.agent_name": "support-agent",
        "room_id": "RM_u52jUOHjoTIF"
      },
      "histogram": {
        "count": "12",
        "sum": 14.73,
        "min": 0.82,
        "max": 1.94,
        "bucketBounds": [
          0.5,
          1,
          1.5,
          2
        ],
        "bucketCounts": [
          "0",
          "3",
          "8",
          "1",
          "0"
        ]
      }
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  },
  "dataStatus": {
    "state": "DATA_STATE_SETTLED",
    "retryAfterSeconds": 0
  }
}

```

## Get session recording URL

`GET /v0/projects/{projectId}/sessions/{sessionId}/recording-url`

Returns a short-lived signed URL for a session recording: its audio or its chat history. When the recording doesn't exist and `dataStatus.state` is `DATA_STATE_SESSION_ACTIVE` or `DATA_STATE_SETTLING`, the response has an empty `url`, because the agent can still upload the recording. In every other state, a session with no recording of that type returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`fileType`** _(RecordingFileType)_ (optional): The recording to sign a URL for. Defaults to `RECORDING_FILE_TYPE_AUDIO`.

To learn more, see [RecordingFileType](#recording-file-type).

- **`expirySeconds`** _(integer)_ (optional): The time that the URL stays valid, in seconds. Defaults to 900 (15 minutes) when unset or 0. The API clamps a larger value to 900, with no error. `expiresAt` gives the expiry that the API granted.

**Response fields**

- **`url`** _(string)_: A signed URL that downloads the recording from storage in the data region of the project. The URL needs no credentials and is valid until `expiresAt`. Audio is Ogg. Chat history is JSON, served with `Content-Encoding: gzip`. Empty when the recording doesn't exist and `dataStatus.state` is `DATA_STATE_SESSION_ACTIVE` or `DATA_STATE_SETTLING`.

- **`recordingStartedAt`** _(timestamp)_: The time that the recording started, as the agent reported it when it uploaded the recording. Use it to align the audio with the transcript.

- **`expiresAt`** _(timestamp)_: The time that the URL stops working: the time of the request plus the granted expiry, after the 15-minute clamp.

- **`dataStatus`** _(DataStatus)_: The data status of the session recording: whether it can still arrive or change. When `url` is empty, `expiresAt` is unset: read again after `retryAfterSeconds`, or after the session ends.

To learn more, see [DataStatus](#data-status).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/recording-url" \
  -G \
  --data-urlencode "fileType=RECORDING_FILE_TYPE_AUDIO" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "url": "https://example-bucket.s3.us-east-1.amazonaws.com/p_f9779j5lpvh/RM_u52jUOHjoTIF/recording.ogg?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=AKIAIOSFODNN7EXAMPLE%2F20260115%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20260115T014500Z&X-Amz-Expires=900&X-Amz-SignedHeaders=host&X-Amz-Signature=3ebb153fb24e4411400e94a9a92b0ec458c3a8473e51e03cd37d4a34c99dfda6",
  "recordingStartedAt": "2026-01-15T01:38:54.201Z",
  "expiresAt": "2026-01-15T02:00:00Z",
  "dataStatus": {
    "state": "DATA_STATE_SETTLED",
    "retryAfterSeconds": 0
  }
}

```

## Get session evals

`GET /v0/projects/{projectId}/sessions/{sessionId}/evals`

Returns the eval results of a session: the newest result of each eval that LiveKit scored on each agent job of the session, with the answer of each criterion, the answers of its judges, and why a failed criterion failed. It also returns the intent and the outcome that LiveKit assigned to each agent job. These are the results that the evals tab of a session on the dashboard shows.

A judge is an LLM that answers a criterion. A failure reason explains a failed criterion of a failed eval, and a failure excerpt quotes the transcript lines that show the failure.

LiveKit scores a session after its agent uploads the session recording, and the judges can take minutes after the session ends. Thus, a session that LiveKit has not scored yet returns empty `evals` and `labels`, with no error. When an eval that you expect is missing, read again a few minutes later. An unknown session, or a session of another project, returns `NotFound`. A session with no results while user data recording is off returns the `ObservabilityDisabled` error.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Response fields**

- **`evals`** _(Array<SessionEval>)_: The newest result of each eval on each agent job of the session, by `evalName`, then by `jobId`. Empty when LiveKit has not scored the session.

To learn more, see [SessionEval](#session-eval).

- **`labels`** _(Array<SessionJobLabels>)_: The intent and the outcome of each agent job that LiveKit labeled, by `jobId`.

To learn more, see [SessionJobLabels](#session-job-labels).

- **`evalNamesUnavailable`** _(boolean)_: True when LiveKit could not read the current names of the evals. Each `evalName` is then the name of the eval when LiveKit scored the session.

- **`labelNamesUnavailable`** _(boolean)_: True when LiveKit could not read the names of the labels. Each `intentName` and `outcomeName` is then empty.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/evals" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "evals": [
    {
      "evalId": "EVAL_7mQx2KpR9vWb",
      "evalName": "Confirms the order number",
      "jobId": "AJ_3kPq8vRtNmXw",
      "agentName": "support-agent",
      "evalRevision": 2,
      "evalVersion": "fe58c13c1e122cec19456ba3d3dcc3e2a0dfb31356588dd5403a782d8e26f676",
      "verdict": "EVAL_VERDICT_PASS",
      "score": 1,
      "passThreshold": 0.8,
      "errorCode": "",
      "scoredAt": "2026-01-15T01:44:03Z",
      "undecidedCount": 0,
      "criteria": [
        {
          "criterionId": "confirmed_order_number",
          "parentId": "",
          "position": 0,
          "depth": 0,
          "kind": "yes_no",
          "label": "Confirmed the order number",
          "verdict": "EVAL_VERDICT_PASS",
          "answer": "yes",
          "pointsPossible": 60,
          "pointsEarned": 60,
          "reasonCode": "",
          "judges": [
            {
              "index": 0,
              "model": "perplexity-flash/pplx-decider-flash-v1.2",
              "outcome": "answered",
              "answer": "yes",
              "probability": 0.97
            }
          ],
          "failureReason": "",
          "failureItemId": "",
          "failureExcerpt": ""
        }
      ]
    }
  ],
  "labels": [
    {
      "jobId": "AJ_3kPq8vRtNmXw",
      "agentName": "support-agent",
      "intentId": "LBL_4nTd8WqLs2Xc",
      "intentName": "Order status",
      "outcomeId": "LBL_9hRk3VmPz6Jy",
      "outcomeName": "Resolved"
    }
  ],
  "evalNamesUnavailable": false,
  "labelNamesUnavailable": false
}

```

## Types

Types used by these endpoints.

### ConfigUpdate

A change to the agent's instructions or tools during the session.

- **`instructions`** _(string)_: The new agent instructions. Empty when the instructions did not change.

- **`toolsAdded`** _(Array<string>)_: The tools the agent gained.

- **`toolsRemoved`** _(Array<string>)_: The tools the agent lost.

### DataState

A state of the session data: whether more of it can still arrive.

This type has these values:

- `DATA_STATE_UNSPECIFIED`
- `DATA_STATE_SESSION_ACTIVE`
- `DATA_STATE_SETTLING`
- `DATA_STATE_SETTLED`

### DataStatus

The status of the session data: whether more of it can still arrive. A read returns the data that exists when it runs, so a response can hold only part of the session data in every state.

- **`state`** _(DataState)_: The state of the session data: whether more of it can still arrive.

To learn more, see [DataState](#data-state).

- **`retryAfterSeconds`** _(integer)_: The number of seconds to wait before you read again. Set only when `state` is `DATA_STATE_SETTLING`, and 0 in every other state.

### EvalJudgeAnswer

The answer of one judge to a criterion. A judge is an LLM that answers the criterion.

- **`index`** _(integer)_: The position of the judge in the panel of the criterion, from 0.

- **`model`** _(string)_: The model of the judge.

- **`outcome`** _(string)_: What the judge did: `answered`, `refused`, `unreadable`, or `failed`.

- **`answer`** _(string)_: The answer of the judge. Empty unless `outcome` is `answered`.

- **`probability`** _(number)_: The probability that the judge gave its answer, from 0 to 1. Unset when the judge gave none.

### EvalVerdict

A verdict of an eval or a criterion.

This type has these values:

- `EVAL_VERDICT_UNSPECIFIED`
- `EVAL_VERDICT_PASS`
- `EVAL_VERDICT_FAIL`
- `EVAL_VERDICT_UNDECIDED`
- `EVAL_VERDICT_NOT_APPLICABLE`
- `EVAL_VERDICT_ERROR`

### LogLevel

The level of a log record, as the logs panel on the dashboard shows and filters it. Python and Node.js agents use different level names, such as `CRITICAL` in Python and `FATAL` in Node.js. Thus, the level of a record comes from its OpenTelemetry severity number, or from its level name when it has no severity number. Each level has the same meaning for Python and Node.js agents.

This type has these values:

- `LOG_LEVEL_UNSPECIFIED`
- `LOG_LEVEL_TRACE`
- `LOG_LEVEL_DEBUG`
- `LOG_LEVEL_INFO`
- `LOG_LEVEL_WARN`
- `LOG_LEVEL_ERROR`
- `LOG_LEVEL_FATAL`

### LogRecord

A log record. `GetSessionLogs` returns the records that the agents of a session exported. `ListProjectLogs` returns the records of a project from all sources.

- **`id`** _(string)_: The ID of the record. It is the same on every read.

- **`timestamp`** _(timestamp)_: When the record was logged.

- **`level`** _(LogLevel)_: The level, mapped onto the LogLevel values.

To learn more, see [LogLevel](#log-level).

- **`severityText`** _(string)_: The name of the level, as the agent logged it, such as `WARN` or `CRITICAL`.

- **`logger`** _(string)_: The logger that wrote the record (its `logger.name` attribute).

- **`message`** _(string)_: The text of the record. A structured logger puts the text in the `event`, `message`, or `msg` field of its body. When a structured body has none of these fields, this field holds the full body as JSON.

- **`bodyFields`** _(Map<string, any>)_: The fields of a structured log body, other than the message. Empty for a plain text body.

- **`attributes`** _(Map<string, any>)_: The attributes of the record, typed and nested as the agent recorded them. They include its resource and scope attributes. When an attribute has two values, the value of the record is used. An integer larger than 2^53 or smaller than -2^53 is a decimal string. Bytes are base64.

- **`traceId`** _(string)_: The ID of the trace that the record was logged in, as lowercase hex. Empty when the record was logged outside a trace. With `spanId`, it links the record to its span in `GetSessionTraces`.

- **`spanId`** _(string)_: The ID of the span that the record was logged in, as lowercase hex. Empty when the record was logged outside a span.

- **`sessionId`** _(string)_: The session ID (`RM_...`) of the record. Empty for a record of no session, which only `ListProjectLogs` returns.

- **`source`** _(LogSource)_: The source of the record. `GetSessionLogs` returns only `LOG_SOURCE_AGENT` records.

To learn more, see [LogSource](#log-source).

### LogSource

The source of a log record.

This type has these values:

- `LOG_SOURCE_UNSPECIFIED`
- `LOG_SOURCE_AGENT`
- `LOG_SOURCE_CLIENT`
- `LOG_SOURCE_PLATFORM`

### Message

A message that a participant spoke, or text added to the conversation.

- **`role`** _(Role)_: Who the message came from.

To learn more, see [Role](#role).

- **`text`** _(string)_: The text of the message. When the agent recorded the text in several parts, newlines join the parts. When `redacted` is `true`, `<redaction type="..."/>` markers replace the PII in the text.

- **`interrupted`** _(boolean)_: When `true`, the user interrupted this agent message before it ended.

- **`redacted`** _(boolean)_: When `true`, PII redaction for the project changed the text.

- **`transcriptConfidence`** _(number)_: The speech-to-text confidence of a spoken user message, from 0 to 1.

- **`startedSpeakingAt`** _(timestamp)_: The time that the speaker started to speak. Unset for a message that was not spoken.

- **`stoppedSpeakingAt`** _(timestamp)_: The time that the speaker stopped speaking. Unset for a message that was not spoken.

- **`e2eLatencyMs`** _(number)_: The end-to-end latency in milliseconds, from the time that the user stopped speaking to the time that the agent started to respond (the agent's `e2e_latency`). Set on an agent message. Unset when the agent did not record it.

- **`llmTtftMs`** _(number)_: The LLM time to first token in milliseconds (`llm_node_ttft`). Set on an agent message. Unset when the agent did not record it.

- **`ttsTtfbMs`** _(number)_: The TTS time to first byte of audio in milliseconds (`tts_node_ttfb`). Set on an agent message. Unset when the agent did not record it.

- **`transcriptionDelayMs`** _(number)_: The time in milliseconds from the end of the user's speech to its final transcript (`transcription_delay`). Set on a user message. Unset when the agent did not record it.

- **`endOfTurnDelayMs`** _(number)_: The time in milliseconds from the end of the user's speech to the time that the agent decided that the turn ended (`end_of_turn_delay`). Set on a user message. Unset when the agent did not record it.

- **`onUserTurnCompletedDelayMs`** _(number)_: The time in milliseconds that the agent spent in its `on_user_turn_completed` callback (`on_user_turn_completed_delay`). Set on a user message. Unset when the agent did not record it.

### MetricHistogram

A summary of the values that a histogram point recorded.

- **`count`** _(int64)_: The number of values recorded.

- **`sum`** _(number)_: The sum of the values. Unset when the agent did not record it.

- **`min`** _(number)_: The minimum value. Unset when the agent did not record it.

- **`max`** _(number)_: The maximum value. Unset when the agent did not record it.

- **`bucketBounds`** _(Array<number>)_: The upper bounds of the histogram buckets. `bucketCounts` has one more count than `bucketBounds`. `bucketCounts[0]` counts the values up to `bucketBounds[0]`. `bucketCounts[i]` counts the values in `(bucketBounds[i-1], bucketBounds[i]]`. The last count counts the values above the last bound. Empty for an exponential histogram.

- **`bucketCounts`** _(Array<int64>)_: The number of values in each histogram bucket. See `bucketBounds`. Empty for an exponential histogram.

### MetricKind

The OpenTelemetry data type of a metric point.

This type has these values:

- `METRIC_KIND_UNSPECIFIED`
- `METRIC_KIND_GAUGE`
- `METRIC_KIND_SUM`
- `METRIC_KIND_HISTOGRAM`
- `METRIC_KIND_EXPONENTIAL_HISTOGRAM`

### MetricPoint

An OpenTelemetry metric data point that an agent of a session exported. It is the raw metric that the agent exports, so it does not exactly match the metrics panel on the dashboard, which calculates its values from the transcript and traces. Only an agent that exports OpenTelemetry metrics to LiveKit Cloud has points. An agent whose code installs its own `MeterProvider` exports no metrics to LiveKit Cloud.

- **`name`** _(string)_: The name of the metric, such as `lk.agents.turn.e2e_latency` or `gen_ai.client.token.usage`. Several metrics with the same attributes can have one name. See `GetSessionMetrics`.

- **`unit`** _(string)_: The unit of the metric, as the agent declared it, such as `s` or `{token}`. Empty when the agent declared no unit.

- **`kind`** _(MetricKind)_: Which kind of metric the point carries, and so which field of `data` is set.

To learn more, see [MetricKind](#metric-kind).

- **`startTime`** _(timestamp)_: The start of the interval that the point covers. An agent exports every 30 seconds, so a sum or histogram covers the time since its previous export. Unset for a gauge.

- **`endTime`** _(timestamp)_: The end of the interval, and the moment a gauge was measured.

- **`attributes`** _(Map<string, any>)_: The attributes of the point, typed and nested as the agent recorded them. They include its resource and scope attributes, such as `room_id`, `job_id`, `lk.agent_name`, and the `model_name` of the model. When an attribute has two values, the value of the point is used. When a session has two agents, the resource attributes can be those of the other agent. An integer larger than 2^53 or smaller than -2^53 is a decimal string. Bytes are base64.

- **`histogram`** _(MetricHistogram)_: The summary of a histogram or exponential histogram. Set when `kind` is `METRIC_KIND_HISTOGRAM` or `METRIC_KIND_EXPONENTIAL_HISTOGRAM`.

At most one of `histogram` and `value` is set.

To learn more, see [MetricHistogram](#metric-histogram).

- **`value`** _(number)_: The value of a gauge or sum. Set when `kind` is `METRIC_KIND_GAUGE` or `METRIC_KIND_SUM`.

At most one of `histogram` and `value` is set.

### RecordingFileType

The type of recording that `GetSessionRecordingURL` returns. To get the conversation of a session as typed items, use `GetSessionTranscript`.

This type has these values:

- `RECORDING_FILE_TYPE_UNSPECIFIED`
- `RECORDING_FILE_TYPE_AUDIO`
- `RECORDING_FILE_TYPE_CHAT_HISTORY`

### Role

The sender of a transcript message.

This type has these values:

- `ROLE_UNSPECIFIED`
- `ROLE_USER`
- `ROLE_AGENT`
- `ROLE_SYSTEM`
- `ROLE_DEVELOPER`

### SessionEval

The newest result of one eval on one agent job of a session, as `GetSessionEvals` returns it.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`evalName`** _(string)_: The current name of the eval, or the name of the eval when LiveKit scored the session when the eval no longer exists or `evalNamesUnavailable` is `true`.

- **`jobId`** _(string)_: The ID of the agent job that LiveKit scored (`AJ_...`). A session with several agent jobs has one item for each eval and job.

- **`agentName`** _(string)_: The name of the agent that ran the job.

- **`evalRevision`** _(integer)_: The revision of the eval that scored the job.

- **`evalVersion`** _(string)_: The hash of the eval version that scored the job.

- **`verdict`** _(EvalVerdict)_: The verdict of the eval.

To learn more, see [EvalVerdict](#eval-verdict).

- **`score`** _(number)_: The score of the eval, from 0 to 1. Unset when the eval has no score.

- **`passThreshold`** _(number)_: The lowest score that passes. Unset when the eval has no threshold.

- **`errorCode`** _(string)_: Why the eval did not run to the end. Empty unless `verdict` is `EVAL_VERDICT_ERROR`.

- **`scoredAt`** _(timestamp)_: The time that LiveKit scored the job.

- **`undecidedCount`** _(integer)_: The number of criteria that the judges could not decide. It explains an `EVAL_VERDICT_UNDECIDED` verdict.

- **`criteria`** _(Array<SessionEvalCriterion>)_: The criteria of the eval, by `position`. A criterion with a `parentId` is a sub-criterion of that criterion.

To learn more, see [SessionEvalCriterion](#session-eval-criterion).

### SessionEvalCriterion

The result of one criterion of an eval on one agent job.

- **`criterionId`** _(string)_: The ID of the criterion in the definition of the eval.

- **`parentId`** _(string)_: The ID of the parent criterion. Empty for a top-level criterion.

- **`position`** _(integer)_: The position of the criterion in the eval, from 0.

- **`depth`** _(integer)_: The nesting depth of the criterion. 0 for a top-level criterion.

- **`kind`** _(string)_: The kind of the criterion: `rule`, `yes_no`, `categorical`, or `numeric`.

- **`label`** _(string)_: The label of the criterion in the definition of the eval.

- **`verdict`** _(EvalVerdict)_: The verdict of the criterion. It is never `EVAL_VERDICT_ERROR`.

To learn more, see [EvalVerdict](#eval-verdict).

- **`answer`** _(string)_: The answer that the judges agreed on, such as `yes`. Empty for a `rule` criterion and for an undecided criterion.

- **`pointsPossible`** _(number)_: The points that the criterion can earn.

- **`pointsEarned`** _(number)_: The points that the criterion earned. Unset when it earned no decision.

- **`reasonCode`** _(string)_: The code that explains an undecided or not applicable verdict, such as `judges_disagree`.

- **`judges`** _(Array<EvalJudgeAnswer>)_: The answer of each judge, by `index`.

To learn more, see [EvalJudgeAnswer](#eval-judge-answer).

- **`failureReason`** _(string)_: Why the criterion failed. It can quote the user or the agent. Set only on a failed criterion of a failed eval, and only when LiveKit could explain it.

- **`failureItemId`** _(string)_: The ID of the transcript item where the failure starts, as `GetSessionTranscript` returns it. Empty when no single item shows the failure.

- **`failureExcerpt`** _(string)_: The transcript lines that show the failure, when it spans more than one item.

### SessionJobLabels

The intent and the outcome that LiveKit assigned to one agent job of a session. An intent is what the user wanted, and an outcome is how the session ended.

- **`jobId`** _(string)_: The ID of the agent job (`AJ_...`).

- **`agentName`** _(string)_: The name of the agent that ran the job.

- **`intentId`** _(string)_: The ID of the intent (`LBL_...`). `other` when no intent matched.

- **`intentName`** _(string)_: The name of the intent. Empty for `other`, or when `labelNamesUnavailable` is `true`.

- **`outcomeId`** _(string)_: The ID of the outcome (`LBL_...`). `other` when no outcome matched.

- **`outcomeName`** _(string)_: The name of the outcome. Empty as `intentName` is.

### Span

A unit of work in the trace of a session, such as an agent turn or an LLM request.

- **`spanId`** _(string)_: The ID of the span, as lowercase hex.

- **`traceId`** _(string)_: The trace ID of the span, as lowercase hex.

- **`parentSpanId`** _(string)_: The ID of the parent span, as lowercase hex. Empty for a root span. The dashboard also shows a span as a root when its parent is not one of the spans of the session.

- **`name`** _(string)_: The span name, as the agent recorded it.

- **`startTime`** _(timestamp)_: When the span started.

- **`endTime`** _(timestamp)_: When the span ended.

- **`kind`** _(SpanKind)_: Where the span sits in the call: internal, server, client, producer, or consumer.

To learn more, see [SpanKind](#span-kind).

- **`status`** _(SpanStatus)_: Whether the span succeeded.

To learn more, see [SpanStatus](#span-status).

- **`statusMessage`** _(string)_: Why the span failed; set when `status` is error.

- **`attributes`** _(Map<string, any>)_: The attributes of the span, typed and nested as the agent recorded them. They include its resource and scope attributes, such as `lk.agent_name`. When an attribute has two values, the value of the span is used. An integer larger than 2^53 or smaller than -2^53 is a decimal string. Bytes are base64.

- **`events`** _(Array<SpanEvent>)_: The events the agent recorded on the span.

To learn more, see [SpanEvent](#span-event).

### SpanEvent

An event with a timestamp that a span recorded, such as an exception.

- **`timestamp`** _(timestamp)_: When the event happened.

- **`name`** _(string)_: The event name, as the agent recorded it.

- **`attributes`** _(Map<string, any>)_: The attributes of the event, typed and nested as the agent recorded them.

### SpanKind

The OpenTelemetry kind of a span.

This type has these values:

- `SPAN_KIND_UNSPECIFIED`
- `SPAN_KIND_INTERNAL`
- `SPAN_KIND_SERVER`
- `SPAN_KIND_CLIENT`
- `SPAN_KIND_PRODUCER`
- `SPAN_KIND_CONSUMER`

### SpanStatus

The OpenTelemetry status code of a span.

This type has these values:

- `SPAN_STATUS_UNSPECIFIED`
- `SPAN_STATUS_OK`
- `SPAN_STATUS_ERROR`

### ToolCall

The agent calling a tool.

- **`name`** _(string)_: The tool the agent called.

- **`callId`** _(string)_: The ID of the call. The `ToolResult` of the call has the same `callId`.

- **`arguments`** _(string)_: The arguments of the call, as a JSON string.

### ToolResult

The output a tool returned for a ToolCall.

- **`name`** _(string)_: The tool that returned the output.

- **`callId`** _(string)_: The `callId` of the `ToolCall` that this result answers.

- **`output`** _(string)_: What the tool returned.

- **`isError`** _(boolean)_: When `true`, the tool failed, and `output` describes the error.

### TranscriptItem

An entry in the conversation of a session. Exactly one of `message`, `toolCall`, `toolResult`, `agentHandoff`, and `configUpdate` is set.

- **`id`** _(string)_: The ID of the item, as the agent assigned it (`item_...`).

- **`timestamp`** _(timestamp)_: The time of the item. For a message, the time that its speaker started to speak, or else the time that the agent created it. For other items, the time that the agent recorded it. Items are ordered by the time that the agent recorded them, so the timestamp of a message can be earlier than the timestamp of the item before it.

- **`agentHandoff`** _(TranscriptItem.AgentHandoff)_: The session passing from one agent to another.

At most one of `agentHandoff`, `configUpdate`, `message`, `toolCall`, and `toolResult` is set.

To learn more, see [TranscriptItem.AgentHandoff](#transcript-item-agent-handoff).

- **`configUpdate`** _(ConfigUpdate)_: A change to the agent's instructions or tools.

At most one of `agentHandoff`, `configUpdate`, `message`, `toolCall`, and `toolResult` is set.

To learn more, see [ConfigUpdate](#config-update).

- **`message`** _(Message)_: Something said, or added to the conversation as text.

At most one of `agentHandoff`, `configUpdate`, `message`, `toolCall`, and `toolResult` is set.

To learn more, see [Message](#message).

- **`toolCall`** _(ToolCall)_: The agent calling a tool.

At most one of `agentHandoff`, `configUpdate`, `message`, `toolCall`, and `toolResult` is set.

To learn more, see [ToolCall](#tool-call).

- **`toolResult`** _(ToolResult)_: The output a tool returned.

At most one of `agentHandoff`, `configUpdate`, `message`, `toolCall`, and `toolResult` is set.

To learn more, see [ToolResult](#tool-result).

### TranscriptItem.AgentHandoff

The session passing from one agent to another.

- **`fromAgentId`** _(string)_: The ID of the agent that hands off the session. Unset for the first agent of the session.

- **`toAgentId`** _(string)_: The agent taking over.
