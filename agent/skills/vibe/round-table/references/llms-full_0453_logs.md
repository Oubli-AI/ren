
## Logs

## Overview

Project logs are the log records from your agents, the client SDKs, and LiveKit. [Log patterns](#list-log-patterns) group the records from your agents and the client SDKs by message, with a count for each group. For the logs of one session, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#get-session-logs).

These endpoints need the Admin role on the project.

> 🔥 **Logs can contain personally identifiable information**
> 
> Log records can contain personally identifiable information (PII) about the people who talk to your agent. Use this data only for the task at hand. Don't copy it into other tools or share it.

When the project has both user data recording and `enableHostedAgentLogs` turned off, every request returns `400` with an `ObservabilityDisabled` detail. To change either setting, [update the project](https://docs.livekit.io/reference/api/projects.md#update-project). To learn more about user data recording, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#overview).

LiveKit keeps log records for 14 days. These endpoints read the last 24 hours unless you set a range. One request reads at most 7 days. A request with a longer range reads only the 7 days before the end of the range.

To call these endpoints from the CLI, use the `lk analytics logs` and `lk analytics log-patterns` commands, for example `lk analytics log-patterns --since 6h`.

## List project logs

`GET /v0/projects/{projectId}/logs`

Lists the log records of a project in a time range, from its agents, its client SDKs, and LiveKit, newest first by default. These are the records that the logs page on the dashboard shows. The chat history is not included, because `GetSessionTranscript` returns it.

When `range.startTime` is unset, the range starts 24 hours before its end. The range includes `range.endTime`, to the millisecond.

The API keeps log records for 14 days. One read returns at most the 7 days before the end of its range. A range that starts earlier returns the records of those 7 days. A range that ends more than 14 days ago returns `InvalidArgument`. A record that arrives after you read a page can have a time that your pages already passed. This read does not return that record. A new read returns it. Records from the last few minutes can still arrive. When `enableUserDataRecording` and `enableHostedAgentLogs` are both `false` for the project, the read returns `FailedPrecondition` with an `ObservabilityDisabled` detail.

Returns a list of [LogRecord](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-record) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`logLevels`** _(Array<LogLevel>)_ (optional): The log levels to return. Returns only the records at these levels. When empty, returns all records, including records with no level. `LOG_LEVEL_UNSPECIFIED` returns `InvalidArgument`.

To learn more, see [LogLevel](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-level).

- **`sources`** _(Array<LogSource>)_ (optional): The sources to return. Returns only the records from these sources. When empty, returns the records from all sources. `LOG_SOURCE_UNSPECIFIED` returns `InvalidArgument`.

To learn more, see [LogSource](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-source).

- **`sessionId`** _(string)_ (optional): The session ID (`RM_...`). Returns only the records of this session. When empty, returns the records of all sessions, and the records of no session.

- **`query`** _(string)_ (optional): A search query, in the syntax of the search box on the logs page of the dashboard. For example, `agent_name:support "timed out"`. Returns only the records that match. At most 4096 bytes. A query that is longer, or that is not valid, returns `InvalidArgument`. The query `@lk.cloud_agent_id:CA_...` returns the records that carry the ID of a cloud agent.

- **`sortOrder`** _(SortOrder)_ (optional): The sort direction of the timestamps. Defaults to descending (newest first).

To learn more, see [SortOrder](https://docs.livekit.io/reference/api/projects/sessions.md#sort-order).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/logs" \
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
  }
}

```

## List log patterns

`GET /v0/projects/{projectId}/log-patterns`

Lists the log patterns of a project in a time range, ranked, with their counts over time. A log pattern is a group of log records that log the same message from one place in the code, at one level. Its template is the message with each variable part, such as a number or an ID, replaced by a placeholder. These are the patterns that the logs page on the dashboard groups the records into.

When `range.startTime` is unset, the range starts 24 hours before its end. The range does not include `range.endTime`.

The API keeps log records for 14 days. One read covers at most the 7 days before the end of its range. A range that starts earlier reads the records of those 7 days. A range that ends more than 14 days ago returns `InvalidArgument`. The read does not count the records of the current minute, and its answer can be up to one minute old. For a range of one day or more, these are five minutes. On a project with many records, the counts can be estimates. Then `estimated` is `true`: the API reads the records of a share of the sessions, and scales the counts. The read does not count the records of agent simulation sessions, unless you set `sessionId`. When `enableUserDataRecording` and `enableHostedAgentLogs` are both `false` for the project, the read returns `FailedPrecondition` with an `ObservabilityDisabled` detail.

Returns a list of [LogPattern](#log-pattern) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`query`** _(string)_ (optional): A search query, in the syntax of the search box on the logs page of the dashboard. For example, `agent_name:support "timed out"`. Returns only the patterns of the records that match. At most 4096 bytes. A query that is longer, or that is not valid, returns `InvalidArgument`.

- **`minLevel`** _(LogLevel)_ (optional): The lowest log level to return. Returns only the patterns at this level or a higher level. Unset means `LOG_LEVEL_WARN`. `LOG_LEVEL_TRACE` returns the patterns at all levels, including the records with no level. A value that is not a `LogLevel` value returns `InvalidArgument`.

To learn more, see [LogLevel](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-level).

- **`sources`** _(Array<LogSource>)_ (optional): The sources to return. Returns only the patterns from these sources. When empty, returns the patterns from agents. Only `LOG_SOURCE_AGENT` and `LOG_SOURCE_CLIENT` have patterns. Another value returns `InvalidArgument`.

To learn more, see [LogSource](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-source).

- **`agentName`** _(string)_ (optional): The agent name. Returns only the patterns of the records that agents with this name logged.

- **`agentId`** _(string)_ (optional): The ID of a cloud agent (`CA_...`). Returns only the patterns of the records that this agent logged.

- **`sessionId`** _(string)_ (optional): The session ID (`RM_...`). Returns only the patterns of the records of this session.

- **`rankBy`** _(LogPatternRank)_ (optional): The rank that chooses which patterns the list returns, and in which order. Defaults to `LOG_PATTERN_RANK_EVENTS`. It does not sort pages: a different rank can return different patterns. A value that is not one of the `LogPatternRank` values returns `InvalidArgument`.

To learn more, see [LogPatternRank](#log-pattern-rank).

**Other response fields**

- **`estimated`** _(boolean)_: When `true`, the counts are estimates. The API read the records of a share of the sessions (`sampleShare`), and scaled the counts.

- **`sampleShare`** _(number)_: The share of the sessions that the API read, from 0 to 1. It is 1 when the counts are exact.

- **`totalEvents`** _(int64)_: The number of records in the range, in all patterns. It includes the patterns that `pageSize` leaves out.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/log-patterns" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "7340291856612054937",
      "template": "Order lookup failed with status <*>",
      "level": "LOG_LEVEL_TRACE",
      "source": "LOG_SOURCE_AGENT",
      "codeFile": "src/agent.py",
      "codeFunc": "lookup_order",
      "logger": "support-agent",
      "events": "3",
      "firstSeen": "2026-01-15T01:12:40.507Z",
      "lastSeen": "2026-01-15T01:41:18.226Z",
      "buckets": [
        {
          "startTime": "2026-01-15T01:00:00Z",
          "events": "3"
        }
      ],
      "variants": [
        {
          "template": "Order lookup failed with status timeout",
          "events": "3"
        }
      ]
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  },
  "estimated": false,
  "sampleShare": 1,
  "totalEvents": "3"
}

```

## Types

Types used by these endpoints.

### LogPattern

A group of log records that log the same message from one place in the code, at one level.

- **`id`** _(string)_: The ID of the pattern, as a decimal string. Two reads of the same records return the same ID. When new records add a placeholder to the template, the pattern gets the ID of the new template.

- **`template`** _(string)_: The message of the records, with each variable part replaced by a placeholder. For example, `<N>` replaces a number. `<*>` replaces a word that is different in the variants. A string in double quotes is not replaced.

- **`level`** _(LogLevel)_: The level of the records. `LOG_LEVEL_UNSPECIFIED` for records with no level.

To learn more, see [LogLevel](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-level).

- **`source`** _(LogSource)_: The source of the records.

To learn more, see [LogSource](https://docs.livekit.io/reference/api/projects/sessions/observability.md#log-source).

- **`codeFile`** _(string)_: The code file that logged the records. Empty when the records have no code location.

- **`codeFunc`** _(string)_: The code function that logged the records. Empty when the records have no code location.

- **`logger`** _(string)_: The logger that wrote the records, such as `livekit.agents`.

- **`events`** _(int64)_: The number of records in the range.

- **`firstSeen`** _(timestamp)_: The time of the first record in the range. When the counts are estimates, it is the first record that the API read.

- **`lastSeen`** _(timestamp)_: The time of the last record in the range. When the counts are estimates, it is the last record that the API read.

- **`buckets`** _(Array<LogPattern.Bucket>)_: The number of records in each interval of the range, oldest first. All intervals have the same length. An interval with no records is not in the list.

To learn more, see [LogPattern.Bucket](#log-pattern-bucket).

- **`variants`** _(Array<Variant>)_: The messages that the pattern groups, with their own counts, most records first. At most 10.

To learn more, see [Variant](#variant).

### LogPattern.Bucket

The number of records of a pattern in one interval.

- **`startTime`** _(timestamp)_: The start of the interval.

- **`events`** _(int64)_: The number of records in the interval.

### LogPatternRank

The rank that chooses which log patterns `ListLogPatterns` returns.

This type has these values:

- `LOG_PATTERN_RANK_UNSPECIFIED`
- `LOG_PATTERN_RANK_EVENTS`
- `LOG_PATTERN_RANK_FIRST_SEEN`
- `LOG_PATTERN_RANK_LAST_SEEN`

### Variant

One message that a pattern groups, with its own count.

- **`template`** _(string)_: The message, with each variable part replaced by a placeholder.

- **`events`** _(int64)_: The number of records with this message.
