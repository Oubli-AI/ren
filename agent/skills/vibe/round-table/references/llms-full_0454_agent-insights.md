
## Agent insights

## Overview

Agent insights are analytics for your agents, such as session and turn counts, interruptions, token usage, and pipeline latency. The [Agents](https://cloud.livekit.io/projects/p_/agents) page of the LiveKit Cloud dashboard shows the same data.

The response has totals for the selected agents, with a breakdown by agent, deployment, and model. Simulated sessions aren't included. To learn more about the metrics, see [Agent insights](https://docs.livekit.io/testing/observability/insights.md).

This endpoint needs the Read role on the project.

The endpoint reads the last 7 days unless you set a range. The range can be at most 30 days.

To call this endpoint from the CLI, use the `lk analytics insights` command, for example `lk analytics insights --since 30d`.

## Get agent insights

`GET /v0/projects/{projectId}/agent-insights`

Returns the agent insights of a project over a time range: the totals and latencies of its agents, one item for each agent, and one item for each model that the agents used. This is the data that the agent dashboards of LiveKit Cloud show.

The data comes from the turns, model requests, and tool calls that the agents recorded. Simulated sessions are not included.

When `range.startTime` is unset, the range starts 7 days before its end. The range does not include `range.endTime`. The range can be at most 30 days.

Errors: a range longer than 30 days, a range whose `startTime` is not before its `endTime`, a range that starts after now, more than 25 agents in `agentIds` and `agentNames` together, or an empty agent ID or name returns `InvalidArgument`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`agentIds`** _(Array<string>)_ (optional): The IDs of cloud agents (`CA_...`). Returns only the data of these agents and of the agents in `agentNames`. When `agentIds` and `agentNames` are both empty, returns the data of every agent of the project. The two lists can have at most 25 entries together.

- **`agentNames`** _(Array<string>)_ (optional): The names of agents. Returns only the data of the agents with these names and of the agents in `agentIds`. A self-hosted agent has no agent ID, so select it by its name.

**Response fields**

- **`summary`** _(AgentInsightsSummary)_: The totals and latencies of the selected agents.

To learn more, see [AgentInsightsSummary](#agent-insights-summary).

- **`agents`** _(Array<AgentInsightsAgent>)_: One item for each agent and deployment, busiest first: by `sessions`, then by `turns`. The maximum is 500.

To learn more, see [AgentInsightsAgent](#agent-insights-agent).

- **`models`** _(Array<AgentInsightsModel>)_: One item for each model that the selected agents used. The `LLM`, `TTS`, and `REALTIME` items come first, by `requests` in descending order. The `STT` items come after them, by `sttAudioSeconds` in descending order. The maximum is 500 items of each group.

To learn more, see [AgentInsightsModel](#agent-insights-model).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-insights" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "summary": {
    "sessions": "412",
    "turns": "3790",
    "interruptions": "286",
    "inputTokens": "18420560",
    "outputTokens": "301240",
    "cachedInputTokens": "9875200",
    "ttsCharacters": "1146300",
    "e2eLatency": {
      "p50Ms": 1180.4,
      "p95Ms": 2105.7,
      "p99Ms": 2930.2,
      "meanMs": 1264.8,
      "maxMs": 6120.5,
      "count": "3412"
    },
    "llmTtft": {
      "p50Ms": 610.2,
      "p95Ms": 1120.6,
      "p99Ms": 1690.3,
      "meanMs": 662.9,
      "maxMs": 4210.8,
      "count": "3655"
    },
    "ttsTtfb": {
      "p50Ms": 210.5,
      "p95Ms": 395.1,
      "p99Ms": 610.4,
      "meanMs": 232.7,
      "maxMs": 1840.2,
      "count": "3655"
    },
    "transcriptionDelay": {
      "p50Ms": 182.3,
      "p95Ms": 340.9,
      "p99Ms": 512.6,
      "meanMs": 198.4,
      "maxMs": 1205.7,
      "count": "3810"
    },
    "endOfUtteranceDelay": {
      "p50Ms": 395.6,
      "p95Ms": 820.4,
      "p99Ms": 1310.8,
      "meanMs": 446.1,
      "maxMs": 3020.3,
      "count": "3810"
    },
    "toolDuration": {
      "p50Ms": 140.2,
      "p95Ms": 455.8,
      "p99Ms": 890.1,
      "meanMs": 190.6,
      "maxMs": 2480.4,
      "count": "1206"
    },
    "realtimeTtft": {
      "p50Ms": 0,
      "p95Ms": 0,
      "p99Ms": 0,
      "meanMs": 0,
      "maxMs": 0,
      "count": "0"
    }
  },
  "agents": [
    {
      "agentId": "CA_Rk7mQx2VbN4s",
      "agentName": "support-agent",
      "deploymentId": "",
      "sessions": "412",
      "turns": "3790",
      "interruptions": "286",
      "inputTokens": "18420560",
      "outputTokens": "301240",
      "e2eLatency": {
        "p50Ms": 1180.4,
        "p95Ms": 2105.7,
        "p99Ms": 2930.2,
        "meanMs": 1264.8,
        "maxMs": 6120.5,
        "count": "3412"
      }
    }
  ],
  "models": [
    {
      "component": "MODEL_COMPONENT_LLM",
      "provider": "livekit",
      "model": "google/gemma-4-31b-it",
      "requests": "4105",
      "sessions": "412",
      "latency": {
        "p50Ms": 598.7,
        "p95Ms": 1098.2,
        "p99Ms": 1655.9,
        "meanMs": 648.3,
        "maxMs": 4210.8,
        "count": "4105"
      },
      "inputTokens": "18420560",
      "outputTokens": "301240",
      "cachedInputTokens": "9875200",
      "ttsCharacters": "0",
      "sttAudioSeconds": 0
    }
  ]
}

```

## Types

Types used by these endpoints.

### AgentInsightsAgent

The totals of one agent and deployment over a time range.

- **`agentId`** _(string)_: The cloud agent ID (`CA_...`). Empty for a self-hosted agent.

- **`agentName`** _(string)_: The agent name.

- **`deploymentId`** _(string)_: The ID of the deployment of the agent. Empty for the production deployment.

- **`sessions`** _(int64)_: The number of distinct sessions in which the agent recorded data. The count is an estimate, as in `sessions` of the summary.

- **`turns`** _(int64)_: The number of turns of the agent.

- **`interruptions`** _(int64)_: The number of turns of the agent that the user interrupted.

- **`inputTokens`** _(int64)_: The number of input tokens of the LLM and realtime model requests of the agent.

- **`outputTokens`** _(int64)_: The number of output tokens of the LLM and realtime model requests of the agent.

- **`e2eLatency`** _(LatencyStats)_: The end-to-end latency of the turns of the agent.

To learn more, see [LatencyStats](#latency-stats).

### AgentInsightsModel

The usage of one model over a time range.

- **`component`** _(ModelComponent)_: The kind of model.

To learn more, see [ModelComponent](#model-component).

- **`provider`** _(string)_: The provider of the model, such as `openai`.

- **`model`** _(string)_: The name of the model, such as `gpt-4.1`. For a TTS that reports no model name, the label of the TTS plugin.

- **`requests`** _(int64)_: The number of requests to the model. `0` for `STT`.

- **`sessions`** _(int64)_: The number of distinct sessions that used the model. The count is an estimate, as in `sessions` of the summary.

- **`latency`** _(LatencyStats)_: The latency of the requests to the model: the time to first token for `LLM` and `REALTIME`, and the time to first byte of audio for `TTS`. For `STT`, `count` is `0`.

To learn more, see [LatencyStats](#latency-stats).

- **`inputTokens`** _(int64)_: The number of input tokens. Set for `LLM` and `REALTIME`.

- **`outputTokens`** _(int64)_: The number of output tokens. Set for `LLM` and `REALTIME`.

- **`cachedInputTokens`** _(int64)_: The number of input tokens that the provider read from its cache. Set for `LLM` and `REALTIME`.

- **`ttsCharacters`** _(int64)_: The number of characters that the agents sent to the model. Set for `TTS`.

- **`sttAudioSeconds`** _(number)_: The seconds of audio that the agents sent to the model. Set for `STT`.

### AgentInsightsSummary

The totals and latencies of the agents of a project over a time range.

- **`sessions`** _(int64)_: The number of distinct sessions in which the agents recorded data. The count is an estimate, and can differ slightly from the exact count when the count is large.

- **`turns`** _(int64)_: The number of agent turns: each response of an agent to the user.

- **`interruptions`** _(int64)_: The number of agent turns that the user interrupted.

- **`inputTokens`** _(int64)_: The number of input tokens of the LLM and realtime model requests.

- **`outputTokens`** _(int64)_: The number of output tokens of the LLM and realtime model requests.

- **`cachedInputTokens`** _(int64)_: The number of input tokens that the model provider read from its cache. These tokens are also in `inputTokens`.

- **`ttsCharacters`** _(int64)_: The number of characters that the agents sent to TTS.

- **`e2eLatency`** _(LatencyStats)_: The end-to-end latency of agent turns: the time from the end of the speech of the user to the start of the response of the agent.

To learn more, see [LatencyStats](#latency-stats).

- **`llmTtft`** _(LatencyStats)_: The LLM time to first token of agent turns that use an LLM and a TTS.

To learn more, see [LatencyStats](#latency-stats).

- **`ttsTtfb`** _(LatencyStats)_: The TTS time to first byte of audio of agent turns that use an LLM and a TTS.

To learn more, see [LatencyStats](#latency-stats).

- **`transcriptionDelay`** _(LatencyStats)_: The transcription delay of user turns: the time from the end of the speech of the user to the final transcript.

To learn more, see [LatencyStats](#latency-stats).

- **`endOfUtteranceDelay`** _(LatencyStats)_: The end-of-utterance delay of user turns: the end-of-turn delay minus the transcription delay. This is the time from the final transcript to the decision of the agent that the turn ended.

To learn more, see [LatencyStats](#latency-stats).

- **`toolDuration`** _(LatencyStats)_: The duration of the tool calls of the agents.

To learn more, see [LatencyStats](#latency-stats).

- **`realtimeTtft`** _(LatencyStats)_: The time to first token of agent turns that use a realtime model.

To learn more, see [LatencyStats](#latency-stats).

### LatencyStats

The statistics of one latency over a time range, in milliseconds. When `count` is `0`, every value is `0`.

- **`p50Ms`** _(number)_: The median. The percentiles are estimates, accurate to about 1%.

- **`p95Ms`** _(number)_: The 95th percentile.

- **`p99Ms`** _(number)_: The 99th percentile.

- **`meanMs`** _(number)_: The mean.

- **`maxMs`** _(number)_: The maximum.

- **`count`** _(int64)_: The number of measurements.

### ModelComponent

The kind of model that an agent used.

This type has these values:

- `MODEL_COMPONENT_UNSPECIFIED`
- `MODEL_COMPONENT_LLM`
- `MODEL_COMPONENT_TTS`
- `MODEL_COMPONENT_STT`
- `MODEL_COMPONENT_REALTIME`
