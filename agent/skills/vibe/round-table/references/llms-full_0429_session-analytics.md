
## Session analytics

## Overview

Use the `lk analytics session` commands to read the observability data of your deployed agent: the transcripts, logs, traces, metrics, and recordings of its sessions. A [coding agent](https://docs.livekit.io/intro/coding-agents.md) can run these commands to find the problems that users have with your agent, such as slow turns, tool errors, and interruptions, and then change your agent code to fix them. You can also use them to debug one session from the terminal. To read data from all sessions of a project, see [Project data](#project).

These commands require LiveKit CLI `v3.0.0` or later. To update the CLI, see [Updates](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#updates).

These commands need [user authentication](https://docs.livekit.io/reference/developer-tools/livekit-cli/auth.md#user-auth). Sign in with `lk cloud auth`. They don't run with an API key. The commands use the project from the `--project` option or your [default project](https://docs.livekit.io/reference/developer-tools/livekit-cli/projects.md#set-default). To install the CLI, see [Install the CLI](https://docs.livekit.io/reference/developer-tools/livekit-cli.md#install-the-cli).

## Rate limits

Each command makes one or more requests to the LiveKit Cloud API, and every request counts toward the [rate limit](https://docs.livekit.io/reference/api.md#rate-limits) of the project. An analysis of many sessions makes several requests for each session, so it can take some time on a large project. If a command fails with status `429`, wait, and then run it again.

## Find a session

These commands find the sessions in a project, and list the participants and events of a session.

### List

List the sessions in a project, most recent first.

```shell
lk analytics session list [options]

```

Options for `session list`:

- `--json` (alias `-j`): Output as JSON.
- `--limit VALUE`: Maximum number of sessions to return. Default: `10`.
- `--since DURATION`: List sessions started within the last DURATION, such as 90m, 6h, 14d or 2w (default 14d unless `--start` is set); can't be used with `--start` or `--end`.
- `--start TIME`: List sessions started on or after TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: List sessions started before TIME (exclusive), a date or time as for `--start`; requires `--start`.
- `--cursor CURSOR`: Page CURSOR from a prior `--json` listing.
- `--status STATUS`: List sessions in STATUS (active or closed); repeatable.
- `--room PREFIX`: List sessions whose room name starts with PREFIX (case-sensitive).
- `--tag TAG`: List sessions carrying TAG; repeatable, matches any.
- `--sort-order ORDER`: Order by start time: ORDER asc or desc, default desc.

#### Examples

List active sessions in rooms whose names start with `support-`:

```shell
lk analytics session list --status active --room support-

```

List sessions from the last 6 hours as JSON:

```shell
lk analytics session list --since 6h --json

```

### Get

Get the details of a session.

```shell
lk analytics session get [options] SESSION_ID

```

Options for `session get`:

- `--json` (alias `-j`): Output as JSON.

### Participants

List the participants in a session.

```shell
lk analytics session participant list [options] SESSION_ID

```

Options for `session participant list`:

- `--json` (alias `-j`): Output as JSON.
- `--sort-by FIELD`: Order by FIELD: joined or left, default joined.
- `--sort-order ORDER`: Order direction: ORDER asc or desc, default desc.
- `--limit VALUE`: Maximum number of participants to read (the server caps a page's size). Default: `50`.

### Events

Print the events of a session, such as participants joining and leaving. To print other events, such as tracks being published, pass `--type` or `--participant`. LiveKit keeps events for 60 days.

```shell
lk analytics session events SESSION_ID [--type TYPE ...] [--participant PA_ID] [--sort-order asc|desc]

```

Options for `session events`:

- `--json` (alias `-j`): Output as JSON.
- `--type TYPE`: Print only events of TYPE, such as participant_joined or track_published; repeatable, matches any (default the dashboard's seven, or with `--participant` its eleven participant types).
- `--participant PA_ID`: Print only the events of the participant session PA_ID, as `lk analytics session participant list` prints it; with no `--type`, the dashboard's eleven participant types, track events included.
- `--sort-order ORDER`: Order by time: ORDER asc or desc, default asc.
- `--limit VALUE`: Maximum number of events to read, reading every page up to it (default one page of the server's default size).

## Agent insights

These commands read the [Agent insights](https://docs.livekit.io/testing/observability/insights.md) data for a session. They need the Admin role on the project.

> 🔥 **Session data contains personally identifiable information**
> 
> Transcripts, recordings, and logs can contain personally identifiable information (PII) about the people who talk to your agent. Use this data only for the task at hand. Don't copy it into other tools or share it. To remove PII before LiveKit stores it, turn on [PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md) for your project.

This data exists only for sessions that run while agent observability is on. Agent observability is on by default. To turn it off for a project, run `lk project update PROJECT_ID --user-data-recording=false`. A separate project setting, `enableHostedAgentLogs`, controls logs from agents that you deploy to LiveKit Cloud. The [logs](#logs) command fails only when both settings are off. To change that setting, [update the project](https://docs.livekit.io/reference/api/projects.md#update-project) through the API. By default, LiveKit deletes this data 30 days after a session ends. To learn more, see [Retention window](https://docs.livekit.io/testing/observability/insights.md#retention-window).

Data for a session can keep arriving for a few minutes after the session ends. While the data can still change, the `transcript`, `logs`, `traces`, and `metrics` commands print a note that tells you when to read the data again. With `--json`, the `dataStatus` field shows the state of the data.

### Transcript

```shell
lk analytics session transcript [options] SESSION_ID

```

Options for `session transcript`:

- `--json` (alias `-j`): Output as JSON.
- `--limit VALUE`: Maximum number of transcript items to read, reading every page up to it (default one page of the server's default size).

### Recording

Print a URL for the audio recording or chat history of a session. The URL is valid for 15 minutes. Add `-o` to also download the file. If the recording isn't ready, the command exits with code 75, and a script can try again later.

```shell
lk analytics session recording SESSION_ID [--type audio|chat-history] [-o FILE|DIR]

```

Options for `session recording`:

- `--json` (alias `-j`): Output as JSON.
- `--type TYPE`: TYPE of recording: audio (the conversation's audio, Ogg) or chat-history (the agent's record of the conversation, JSON). Default: `audio`.
- `--output FILE` (alias `-o`): Also download the recording to FILE, replacing it if it exists, or into a directory as SESSION_ID-audio.ogg or SESSION_ID-chat-history.json, numbered rather than replacing a file.

#### Examples

Download the audio recording to the working directory:

```shell
lk analytics session recording SESSION_ID -o .

```

Download the chat history:

```shell
lk analytics session recording SESSION_ID --type chat-history -o .

```

### Logs

Print the agent's logs for a session.

```shell
lk analytics session logs SESSION_ID [--log-level LEVEL ...] [--sort-order asc|desc]

```

Options for `session logs`:

- `--json` (alias `-j`): Output as JSON.
- `--log-level LEVEL`: Print only records at LEVEL: trace, debug, info, warn, error or fatal; repeatable, matches any (default every record).
- `--sort-order ORDER`: Order by time: ORDER asc or desc, default asc.
- `--limit VALUE`: Maximum number of records to read, reading every page up to it (default one page of the server's default size).

#### Examples

Print only the warning and error logs:

```shell
lk analytics session logs SESSION_ID --log-level warn --log-level error

```

### Traces

Print the trace spans of a session as a tree.

```shell
lk analytics session traces [options] SESSION_ID

```

Options for `session traces`:

- `--json` (alias `-j`): Output as JSON.
- `--limit VALUE`: Maximum number of spans to read, reading every page up to it (default one page of the server's default size).

### Metrics

Print the metric points that the agents in the session exported. These raw metrics don't always match the metrics panel in the dashboard. The panel uses the transcript and traces.

```shell
lk analytics session metrics SESSION_ID [--name NAME ...]

```

Options for `session metrics`:

- `--json` (alias `-j`): Output as JSON.
- `--name NAME`: Print only the points of the metric named NAME, matched exactly, such as lk.agents.turn.e2e_latency; repeatable (default every metric).
- `--limit VALUE`: Maximum number of points to read, reading every page up to it (default one page of the server's default size).

#### Examples

Print one metric by name:

```shell
lk analytics session metrics SESSION_ID --name lk.agents.turn.e2e_latency

```

## Project data

These commands read data from all sessions of a project: its log records, its log patterns, and the totals and latencies of its agents. A [coding agent](https://docs.livekit.io/intro/coding-agents.md) can run them to find problems that affect many sessions, before it reads one session in detail. Times print in your local time. These commands require LiveKit CLI `v2.20.2` or later.

The commands read the records in a time range. The range ends at the `--end` time, which defaults to now. It starts at the `--start` time, or at the `--since` duration before now. You can't use `--since` with `--start` or `--end`. The default start is different for each command.

### Logs

Print the log records of a project, the same records that the logs page in the dashboard shows. By default, the command prints the newest records first. Each line shows the time, level, source, session, logger, and message of one record. With `--json`, the command also prints the attributes of each record. This command needs the Admin role.

```shell
lk analytics logs [--since DURATION | --start TIME [--end TIME]] [--log-level LEVEL ...] [--source SOURCE ...] [--session-id RM_ID] [--query QUERY] [--sort-order asc|desc] [--limit N]

```

Options for `logs`:

- `--json` (alias `-j`): Output as JSON.
- `--since DURATION`: Read the last DURATION, such as 15m, 6h, 2d or 1w (default 24h); can't be used with `--start` or `--end`.
- `--start TIME`: Read from TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: Read up to TIME, a date or time as for `--start` (default now).
- `--log-level LEVEL`: Print only records at LEVEL: trace, debug, info, warn, error or fatal; repeatable, matches any (default every record).
- `--source SOURCE`: Print only records from SOURCE: agent, client (the client SDKs) or platform (LiveKit's own, such as a participant joining); repeatable, matches any (default every source).
- `--session-id RM_ID`: Print only the records of the session RM_ID.
- `--query QUERY`: Print only records that match QUERY, in the dashboard's log search syntax, such as @lk.cloud_agent_id:CA_ID (see the description).
- `--sort-order ORDER`: Order by time: ORDER asc or desc, default desc.
- `--limit VALUE`: Maximum number of records to read, reading every page up to it (default one page of the server's default size).

By default, the command reads the 24 hours before `--end`. One read returns at most the 7 days before the end of its range. LiveKit keeps log records for 14 days, and the records from the last few minutes can still arrive.

The `--query` option takes a search in the syntax of the logs search box in the dashboard:

- A field, such as `agent_name:NAME`, `room_id:RM_ID`, or `severity_text:ERROR`.
- An attribute, with `@` before its name, such as `@lk.cloud_agent_id:CA_ID`.
- Text that the message contains, such as `"timed out"`.

Combine clauses with `AND`, `OR`, and `NOT`. A space between clauses works like `AND`. An asterisk (`*`) matches any characters.

#### Examples

Print the errors from the agents in the last hour:

```shell
lk analytics logs --since 1h --source agent --log-level error

```

### Log patterns

Print the log patterns of a project. A log pattern groups the records that log the same message, from one place in the code, at one level. Its template is the message, with a placeholder for each part that changes, such as a number or an ID. Placeholders look like `<N>` or `<*>`. The logs page in the dashboard shows the same patterns. This command needs the Admin role.

```shell
lk analytics log-patterns [--since DURATION | --start TIME [--end TIME]] [--min-level LEVEL] [--source SOURCE ...] [--agent-name NAME] [--agent-id CA_ID] [--session-id RM_ID] [--query QUERY] [--rank RANK] [--limit N]

```

Options for `log-patterns`:

- `--json` (alias `-j`): Output as JSON.
- `--since DURATION`: Read the last DURATION, such as 15m, 6h, 2d or 1w (default 24h); can't be used with `--start` or `--end`.
- `--start TIME`: Read from TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: Read up to TIME, a date or time as for `--start` (default now).
- `--min-level LEVEL`: Print only patterns at LEVEL or higher: trace (every level, records with none included), debug, info, warn, error or fatal (default warn).
- `--source SOURCE`: Print only patterns from SOURCE: agent or client (the client SDKs); repeatable, matches any (default agent).
- `--agent-name NAME`: Print only the patterns of the agents named NAME.
- `--agent-id CA_ID`: Print only the patterns of the cloud agent CA_ID.
- `--session-id RM_ID`: Print only the patterns of the session RM_ID.
- `--query QUERY`: Count only records that match QUERY, in the dashboard's log search syntax, such as @lk.cloud_agent_id:CA_ID (see the description).
- `--rank RANK`: Which patterns to print, best first: RANK events (most records), first-seen or last-seen (newest first or last record); default events.
- `--limit N`: Print at most N patterns (1-200, default 50).

Each row shows one pattern: its number of records, its level and source, the times of its first and last records, and its template. With `--json`, the command also prints the counts of each pattern over time, its variants, and its logger and code location.

By default, the command prints the 50 patterns with the most records, from the agents' records at `WARN` level or higher, in the 24 hours before `--end`. One read covers at most the 7 days before the end of its range. The counts don't include the current minute, or the current five minutes for a range of a day or more. They also don't include simulated sessions, unless `--session-id` names one. On a project with many records, the counts are estimates from a sample of sessions, and the command prints a note that says so.

The `--query` option takes the same search syntax as the [`logs` command](#project-logs).

#### Examples

Print the error patterns of one agent that started in the last day:

```shell
lk analytics log-patterns --since 1d --agent-name support-agent --min-level error --rank first-seen

```

### Insights

Print the data that the agent dashboards in LiveKit Cloud show, from the turns, model requests, and tool calls of the agents in a project. The output has the totals and the measured latencies, such as end-to-end latency and LLM time to first token. It also has one row for each agent and deployment, and one row for each model that the agents used.

```shell
lk analytics insights [--since DURATION | --start TIME [--end TIME]] [--agent-id CA_ID ...] [--agent-name NAME ...]

```

Options for `insights`:

- `--json` (alias `-j`): Output as JSON.
- `--since DURATION`: Read the last DURATION, such as 15m, 6h, 2d or 1w (default 7d); can't be used with `--start` or `--end`.
- `--start TIME`: Read from TIME: a UTC date (YYYY-MM-DD) or an RFC 3339 time, such as 2026-01-02T15:04:05Z.
- `--end TIME`: Read up to TIME, a date or time as for `--start` (default now).
- `--agent-id CA_ID`: Print only the data of the cloud agent CA_ID; repeatable, with `--agent-name` matches any (default every agent).
- `--agent-name NAME`: Print only the data of the agents named NAME; repeatable, with `--agent-id` matches any (default every agent).

By default, the command reads the 7 days before `--end`. The range can be at most 30 days. Simulated sessions aren't included. You can select at most 25 agents with `--agent-id` and `--agent-name` together. A self-hosted agent has no agent ID, so select it by name.
