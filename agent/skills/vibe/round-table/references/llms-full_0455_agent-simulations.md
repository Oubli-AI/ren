
## Agent Simulations

## Overview

A [simulation run](https://docs.livekit.io/testing/simulations.md) tests an agent against a set of scenarios, and a judge model grades each conversation. To run your own scenarios, send them in `scenarioGroup` when you [create a run](#create-simulation-run). To have LiveKit generate scenarios from your agent code instead, set `numSimulations` and upload the code.

To upload your agent's code:

1. Pack the agent project directory into a `.tar.gz` archive.
2. Send the archive to the `url` in the `presignedPostRequest` of the response, as a `multipart/form-data` POST. Include each entry of `values` as a form field, and the archive in a field named `file`.
3. [Confirm the upload](#confirm-simulation-source-upload) with your agent's entrypoint file, such as `agent.py`, in `codeEntrypoint`. LiveKit generates the scenarios from the code.

Reading a run needs the Read role on the project. Creating, confirming, cancelling, and generating a scenario need the Write role.

To call these endpoints from the CLI, use the `lk agent simulate list`, `get`, and `cancel` commands, for example `lk agent simulate list`.

## The simulation run object

- **`id`** _(string)_: The `id` value.

- **`projectId`** _(string)_: The `projectId` value.

- **`status`** _(SimulationRun.Status)_: The `status` value.

To learn more, see [SimulationRun.Status](#simulation-run-status).

- **`agentDescription`** _(string)_: The `agentDescription` value.

- **`error`** _(string)_: The `error` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

- **`jobs`** _(Array<Job>)_: The `jobs` value.

To learn more, see [Job](#job).

- **`agentName`** _(string)_: The `agentName` value.

- **`scenarioGroup`** _(ScenarioGroup)_: The `scenarioGroup` value.

To learn more, see [ScenarioGroup](#scenario-group).

- **`endedAt`** _(timestamp)_: The `endedAt` value.

- **`jobCount`** _(int32)_: The `jobCount` value.

- **`passedCount`** _(int32)_: The `passedCount` value.

- **`failedCount`** _(int32)_: The `failedCount` value.

- **`numSimulations`** _(int32)_: The `numSimulations` value.

- **`usage`** _(SimulationRun.Usage)_: Aggregate usage across all jobs in this run (sum of Job.usage).

To learn more, see [SimulationRun.Usage](#simulation-run-usage).

- **`concurrency`** _(int32)_: Maximum simulate jobs running in parallel for this run (0 = server default).

- **`mode`** _(SimulationMode)_: Conversation mode for every job in this run; unspecified = TEXT.

To learn more, see [SimulationMode](#simulation-mode).

- **`metrics`** _(RunMetrics)_: Run-level aggregates over this run's jobs.

To learn more, see [RunMetrics](#run-metrics).

- **`summaryZstd`** _(string (byte))_: Zstd-compressed SimulationRunSummary: decompress, then proto.Unmarshal. Compressed by default so the blob ships as-is on every hop.

- **`issueCount`** _(int32)_: How many issues the stored summary flagged. Present only once a summary landed — absent and 0 differ ("never summarized" vs "no issues") — and List responses carry it without the summary blob itself.

- **`ci`** _(CI)_: The pipeline this run came from; unset when it did not come from one.

To learn more, see [CI](#ci).

- **`sampling`** _(SamplingOptions)_: Absent when the run ran each scenario once and required it to pass.

To learn more, see [SamplingOptions](#sampling-options).

- **`personaModel`** _(string)_: The `personaModel` value.

**The simulation run object**

```json
{
  "id": string,
  "projectId": string,
  "status": SimulationRun.Status,
  "agentDescription": string,
  "error": string,
  "createdAt": timestamp,
  "jobs": Array<Job>,
  "agentName": string,
  "scenarioGroup": ScenarioGroup,
  "endedAt": timestamp,
  "jobCount": int32,
  "passedCount": int32,
  "failedCount": int32,
  "numSimulations": int32,
  "usage": SimulationRun.Usage,
  "concurrency": int32,
  "mode": SimulationMode,
  "metrics": RunMetrics,
  "summaryZstd": string (byte),
  "issueCount": int32,
  "ci": CI,
  "sampling": SamplingOptions,
  "personaModel": string
}

```

## List simulation runs

`GET /v0/projects/{projectId}/simulation-runs`

Lists the runs of a project, newest first. You can filter the runs by status, agent, conversation mode, and time window. Each run includes its counts (`jobCount`, `passedCount`, `failedCount`, and `issueCount`), but not its jobs or its summary.

Returns a list of [SimulationRun](#the-simulation-run-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`status`** _(SimulationRun.Status)_ (optional): A run status. Returns only the runs in this status.

To learn more, see [SimulationRun.Status](#simulation-run-status).

- **`agentName`** _(string)_ (optional): An agent name. Returns only the runs of the agent with this exact name.

- **`startTime`** _(string (date-time))_ (optional): The start of the window on the creation time of the run, inclusive. When unset, the window starts 60 days before `endTime`. The window can be at most 60 days. A longer window returns `InvalidArgument`.

- **`endTime`** _(string (date-time))_ (optional): The end of the window on the creation time of the run, exclusive. When unset, the window ends now.

- **`mode`** _(SimulationMode)_ (optional): A conversation mode. Returns only the runs in this mode.

To learn more, see [SimulationMode](#simulation-mode).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "SR_8kQmv3TdwZpL",
      "projectId": "p_f9779j5lpvh",
      "status": "STATUS_COMPLETED",
      "agentDescription": "A billing support agent that answers questions about invoices and plans.",
      "error": "",
      "createdAt": "2026-01-15T01:30:15Z",
      "jobs": [],
      "agentName": "support-agent",
      "scenarioGroup": {
        "name": "Billing questions",
        "scenarios": [],
        "id": ""
      },
      "endedAt": "2026-01-15T01:33:57Z",
      "jobCount": 12,
      "passedCount": 10,
      "failedCount": 2,
      "numSimulations": 12,
      "usage": {
        "textTurnsCount": 0,
        "audioTurnsCount": 108
      },
      "concurrency": 4,
      "mode": "SIMULATION_MODE_AUDIO",
      "metrics": {
        "scenarioPassRate": 0.8333333,
        "overallScore": 0.8125,
        "stt": {
          "wer": 0.0523,
          "words": 1530,
          "wordErrors": 80,
          "cer": 0.0216,
          "chars": 7980,
          "charErrors": 172,
          "sttDelayMs": 335,
          "entityRecognition": 0.9583333,
          "entitiesUttered": 24,
          "entitiesRecognized": 23,
          "entityRecall": 1,
          "entitiesAcquiredUttered": 12,
          "entitiesAcquiredRecognized": 12
        },
        "llm": {
          "ttftMs": 940,
          "ttfsMs": 1265,
          "tokensPerSecond": 128.4
        },
        "tts": {
          "ttfbMs": 251,
          "wer": 0.0152,
          "words": 2240,
          "wordErrors": 34,
          "cer": 0.008,
          "chars": 12150,
          "charErrors": 97,
          "entityRecognition": 0.9722222,
          "entitiesUttered": 36,
          "entitiesRecognized": 35,
          "entityRecall": 1,
          "entitiesAcquiredUttered": 24,
          "entitiesAcquiredRecognized": 24
        },
        "conversation": {
          "turnTakingScore": 0.88,
          "heardE2eLatencyP50Ms": 1310,
          "heardE2eLatencyP95Ms": 1960,
          "heardE2eLatencyP99Ms": 2380,
          "timeToYieldMs": 380,
          "eotMispredictionCount": 0,
          "overlapRatio": 0.03,
          "overlapSpeechMs": 640,
          "totalSpeechMs": 21400,
          "awkwardSilenceCount": 0,
          "unansweredTurns": 0,
          "falseInterruptionCount": 0,
          "e2eLatencyMs": 1225,
          "backchannelCount": 2
        },
        "conciseness": 0.875,
        "conversationProgression": 0.9166667
      },
      "summaryZstd": "",
      "issueCount": 1,
      "personaModel": "general"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create simulation run

`POST /v0/projects/{projectId}/simulation-runs`

Creates a simulation run. With a `scenarioGroup`, the run starts immediately and the response has no upload target. Without a `scenarioGroup`, the run waits in `PENDING_UPLOAD` for the agent source that the API generates scenarios from. Upload the source to the returned presigned POST, then call `ConfirmSimulationSourceUpload`. A run that stays pending for one hour fails. This RPC is not idempotent: a retry starts a second run.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`agentName`** _(string)_ (optional): The name of the agent under test. Each job dispatches this agent into the simulation room, so the agent must be deployed or running before the run starts. When empty, the run uses the default agent of the project. When `sipCallTo` is set, no job dispatches the agent. The run records the name, and `ListSimulationRuns` can filter on it.

- **`numSimulations`** _(int32)_ (optional): The number of scenarios to generate from the agent source when `scenarioGroup` is unset. Defaults to 20. Maximum is 250; a larger value returns `InvalidArgument`.

- **`region`** _(string)_ (optional): Reserved. Must be empty. The API chooses where the run happens.

- **`scenarioGroup`** _(ScenarioGroup)_ (optional): The scenarios to run, with the contents of a `scenarios.yaml` file. When non-empty, the run plays only these scenarios and does not generate `numSimulations` scenarios. The run needs no source upload and starts immediately. The total number of jobs (scenarios multiplied by `sampling.samples`) can be at most 250; a larger run returns `InvalidArgument`.

To learn more, see [ScenarioGroup](#scenario-group).

- **`concurrency`** _(int32)_ (optional): The maximum number of jobs that run in parallel. The maximum value is 20. A larger value returns `InvalidArgument`. The concurrency quota of the project can run fewer jobs at a time. When unset, the API uses its default.

- **`mode`** _(SimulationMode)_ (optional): The conversation mode of each job. Unset means `TEXT`.

To learn more, see [SimulationMode](#simulation-mode).

- **`backgroundNoise`** _(boolean)_ (optional): When `true`, the simulated user has background noise. Applies only in `AUDIO` mode.

- **`lowQualityMicrophone`** _(boolean)_ (optional): When `true`, the simulated user has a low-quality microphone. Applies only in `AUDIO` mode.

- **`packetLoss`** _(boolean)_ (optional): When `true`, the audio of the simulated user has packet loss. Applies only in `AUDIO` mode.

- **`ci`** _(CI)_ (optional): The CI pipeline that started the run. Use it to link a run to its commit.

To learn more, see [CI](#ci).

- **`sampling`** _(SamplingOptions)_ (optional): Per-scenario sampling settings. Applies only to a run with a non-empty `scenarioGroup`. Without one, a `samples` value greater than 1 returns `InvalidArgument`, and the run ignores `passRate`. `samples` must be odd and at most 3, and `passRate` must be greater than 0 and at most 1. When unset, each scenario runs once and must pass.

To learn more, see [SamplingOptions](#sampling-options).

- **`sipCallTo`** _(string)_ (optional): The phone number or SIP user to call instead of dispatching `agentName`. The call goes to the host of the outbound trunk, so do not use a full SIP URI. Requires `AUDIO` mode and a non-empty `scenarioGroup`: a run without them returns `InvalidArgument`. Set `sipTrunkId` or `sipNumber` too. The create checks neither the form of `sipCallTo` nor the trunk and number: each job places its call with them, so a full SIP URI, or a run with neither `sipTrunkId` nor `sipNumber`, fails every job, not the create.

- **`sipTrunkId`** _(string)_ (optional): The outbound trunk ID (`ST_...`) to place `sipCallTo` calls through. Requires `sipCallTo`. When empty, calls go out from `sipNumber`, which must be a LiveKit phone number owned by the project. Calls from a LiveKit phone number need the Enterprise plan.

- **`sipNumber`** _(string)_ (optional): The caller phone number for `sipCallTo` calls: a LiveKit phone number owned by the project, or a number on `sipTrunkId`. Requires `sipCallTo`. Each job checks the number when it places its call, so a number that the project does not own fails every job, not the create.

- **`deployment`** _(string)_ (optional): The named deployment of `agentName` to dispatch to. When empty, dispatches to the production deployment.

- **`personaModel`** _(string)_ (optional): The model that plays the simulated user: `general` or `usim-v1`. When empty, uses `general`. Any other value returns `InvalidArgument`.

**Response fields**

- **`simulationRunId`** _(string)_: The `simulationRunId` value.

- **`presignedPostRequest`** _(PresignedPostRequest)_: The presigned POST to upload the agent source archive that the API generates scenarios from. After the upload, call `ConfirmSimulationSourceUpload`. Unset when the run has a `scenarioGroup`.

To learn more, see [PresignedPostRequest](#presigned-post-request).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "agentName": "support-agent",
    "numSimulations": 12,
    "mode": "SIMULATION_MODE_AUDIO",
    "concurrency": 4
  }'

```

**Response**

```json
{
  "simulationRunId": "SR_8kQmv3TdwZpL",
  "presignedPostRequest": {
    "url": "https://example-bucket.s3.us-east-1.amazonaws.com/",
    "values": {
      "key": "p_f9779j5lpvh/SR_8kQmv3TdwZpL/source.tar.gz",
      "x-amz-algorithm": "AWS4-HMAC-SHA256",
      "x-amz-credential": "AKIAIOSFODNN7EXAMPLE/20260115/us-east-1/s3/aws4_request",
      "x-amz-date": "20260115T013015Z",
      "policy": "eyJleHBpcmF0aW9uIjoiMjAyNi0wMS0xNVQwMjozMDoxNVoiLCJjb25kaXRpb25zIjpbeyJidWNrZXQiOiJsaXZla2l0LXNpbXVsYXRpb24tc291cmNlcyJ9LHsia2V5IjoicF9mOTc3OWo1bHB2aC9TUl84a1FtdjNUZHdacEwvc291cmNlLnRhci5neiJ9LHsieC1hbXotYWxnb3JpdGhtIjoiQVdTNC1ITUFDLVNIQTI1NiJ9LHsieC1hbXotY3JlZGVudGlhbCI6IkFLSUFJT1NGT0ROTjdFWEFNUExFLzIwMjYwMTE1L3VzLWVhc3QtMS9zMy9hd3M0X3JlcXVlc3QifSx7IngtYW16LWRhdGUiOiIyMDI2MDExNVQwMTMwMTVaIn0sWyJjb250ZW50LWxlbmd0aC1yYW5nZSIsMCw1MjQyODgwMF1dfQ==",
      "x-amz-signature": "823412d1eacb67956220e532959f0104603057c88704863ca38e7cd188fda812"
    }
  }
}

```

## Get simulation run

`GET /v0/projects/{projectId}/simulation-runs/{simulationRunId}`

Returns one run with its jobs and aggregate metrics. The response does not include the compressed summary (`summaryZstd`). To get the summary, call `GetSimulationRunSummary`.

Returns the [SimulationRun](#the-simulation-run-object) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`simulationRunId`** _(string)_: The `simulationRunId` path parameter.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs/${SIMULATION_RUN_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "run": {
    "id": "SR_8kQmv3TdwZpL",
    "projectId": "p_f9779j5lpvh",
    "status": "STATUS_COMPLETED",
    "agentDescription": "A billing support agent that answers questions about invoices and plans.",
    "error": "",
    "createdAt": "2026-01-15T01:30:15Z",
    "jobs": [
      {
        "id": "SRJ_4hVnc8RtKqmW",
        "status": "STATUS_COMPLETED",
        "instructions": "You are a customer whose monthly invoice rose from $40 to $115. Ask why, and push back once if the first answer is vague.",
        "error": "",
        "agentExpectations": "The agent names the line item that changed, gives the amount, and offers to send the invoice. It does not promise a refund.",
        "label": "Customer asks why an invoice went up",
        "tags": [],
        "roomName": "sim-SRJ_4hVnc8RtKqmW-7Qa2WkPt",
        "startedAt": "2026-01-15T01:30:52Z",
        "endedAt": "2026-01-15T01:31:24Z",
        "roomId": "RM_x4Lq9BvTdnCe",
        "usage": {
          "textTurnsCount": 0,
          "audioTurnsCount": 9
        },
        "metrics": {
          "taskCompletion": 1,
          "overallScore": 0.95,
          "stt": {
            "wer": 0.04,
            "words": 125,
            "wordErrors": 5,
            "cer": 0.0215,
            "chars": 652,
            "charErrors": 14,
            "sttDelayMs": 310,
            "entityRecognition": 1,
            "entitiesUttered": 2,
            "entitiesRecognized": 2,
            "entityRecall": 1,
            "entitiesAcquiredUttered": 1,
            "entitiesAcquiredRecognized": 1
          },
          "llm": {
            "ttftMs": 852,
            "ttfsMs": 1140,
            "tokensPerSecond": 115.8
          },
          "tts": {
            "ttfbMs": 238,
            "wer": 0.016,
            "words": 187,
            "wordErrors": 3,
            "cer": 0.0079,
            "chars": 1012,
            "charErrors": 8,
            "entityRecognition": 1,
            "entitiesUttered": 3,
            "entitiesRecognized": 3,
            "entityRecall": 1,
            "entitiesAcquiredUttered": 2,
            "entitiesAcquiredRecognized": 2
          },
          "conversation": {
            "turnTakingScore": 0.92,
            "heardE2eLatencyP50Ms": 1240,
            "heardE2eLatencyP95Ms": 1810,
            "heardE2eLatencyP99Ms": 2050,
            "timeToYieldMs": 380,
            "eotMispredictionCount": 0,
            "overlapRatio": 0.03,
            "overlapSpeechMs": 640,
            "totalSpeechMs": 21400,
            "awkwardSilenceCount": 0,
            "unansweredTurns": 0,
            "falseInterruptionCount": 0,
            "e2eLatencyMs": 1180,
            "backchannelCount": 2
          },
          "turns": [
            {
              "index": 2,
              "role": "ASSISTANT",
              "text": "Your plan stayed the same. The change is session minutes: 4,210 this month against 1,100 last month, at $0.018 a minute. I can send you the invoice.",
              "startMs": 5180,
              "endMs": 11240,
              "sttDelayMs": 290,
              "llmTtftMs": 840,
              "llmTtfsMs": 1120,
              "llmTps": 117.2,
              "ttsTtfbMs": 231,
              "e2eLatencyMs": 1190,
              "heardE2eLatencyMs": 1260,
              "timeToYieldMs": 0,
              "turnTakingScore": 1,
              "conciseness": 1,
              "eotMisprediction": false,
              "awkwardSilence": false,
              "unanswered": false,
              "entities": [
                {
                  "said": "4,210",
                  "heard": "4210",
                  "recognized": true
                }
              ],
              "itemId": "item_4f21a7c9b80e"
            }
          ],
          "judgeModel": "google/gemma-4-31b-it",
          "hasRemoteSession": true,
          "t0": "2026-01-15T01:30:53.412Z",
          "conciseness": 0.875,
          "unnecessaryToolCalls": false,
          "informationLoss": false,
          "redundantStatements": false,
          "poorQuestionQuality": false,
          "conversationProgression": 1,
          "endReason": "END_REASON_SCENARIO_COMPLETED",
          "callerLanguage": "en",
          "callerListenLanguage": "",
          "impairments": {
            "backgroundNoise": true,
            "lowQualityMicrophone": false,
            "packetLoss": false
          }
        },
        "scenarioId": "SCN_7Qa2WkPtR8mz",
        "sample": 1,
        "failureReason": "FAILURE_REASON_AGENT_JOIN_TIMEOUT"
      }
    ],
    "agentName": "support-agent",
    "scenarioGroup": {
      "name": "Billing questions",
      "scenarios": [
        {
          "label": "Customer asks why an invoice went up",
          "instructions": "You are a customer whose monthly invoice rose from $40 to $115. Ask why, and push back once if the first answer is vague.",
          "agentExpectations": "The agent names the line item that changed, gives the amount, and offers to send the invoice. It does not promise a refund.",
          "tags": {},
          "userdata": "",
          "id": "SCN_7Qa2WkPtR8mz"
        }
      ],
      "id": ""
    },
    "endedAt": "2026-01-15T01:33:57Z",
    "jobCount": 12,
    "passedCount": 10,
    "failedCount": 2,
    "numSimulations": 12,
    "usage": {
      "textTurnsCount": 0,
      "audioTurnsCount": 108
    },
    "concurrency": 4,
    "mode": "SIMULATION_MODE_AUDIO",
    "metrics": {
      "scenarioPassRate": 0.8333333,
      "overallScore": 0.8125,
      "stt": {
        "wer": 0.0523,
        "words": 1530,
        "wordErrors": 80,
        "cer": 0.0216,
        "chars": 7980,
        "charErrors": 172,
        "sttDelayMs": 335,
        "entityRecognition": 0.9583333,
        "entitiesUttered": 24,
        "entitiesRecognized": 23,
        "entityRecall": 1,
        "entitiesAcquiredUttered": 12,
        "entitiesAcquiredRecognized": 12
      },
      "llm": {
        "ttftMs": 940,
        "ttfsMs": 1265,
        "tokensPerSecond": 128.4
      },
      "tts": {
        "ttfbMs": 251,
        "wer": 0.0152,
        "words": 2240,
        "wordErrors": 34,
        "cer": 0.008,
        "chars": 12150,
        "charErrors": 97,
        "entityRecognition": 0.9722222,
        "entitiesUttered": 36,
        "entitiesRecognized": 35,
        "entityRecall": 1,
        "entitiesAcquiredUttered": 24,
        "entitiesAcquiredRecognized": 24
      },
      "conversation": {
        "turnTakingScore": 0.88,
        "heardE2eLatencyP50Ms": 1310,
        "heardE2eLatencyP95Ms": 1960,
        "heardE2eLatencyP99Ms": 2380,
        "timeToYieldMs": 380,
        "eotMispredictionCount": 0,
        "overlapRatio": 0.03,
        "overlapSpeechMs": 640,
        "totalSpeechMs": 21400,
        "awkwardSilenceCount": 0,
        "unansweredTurns": 0,
        "falseInterruptionCount": 0,
        "e2eLatencyMs": 1225,
        "backchannelCount": 2
      },
      "conciseness": 0.875,
      "conversationProgression": 0.9166667
    },
    "summaryZstd": "",
    "issueCount": 1,
    "personaModel": "general"
  }
}

```

## Count simulation runs

`GET /v0/projects/{projectId}/simulation-runs:counts`

Returns a histogram of the runs in the window [`startTime`, `endTime`). It takes the same filters as `ListSimulationRuns`, so the histogram and the list describe the same set of runs. Both bounds are required, and `endTime` must be after `startTime`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`startTime`** _(string (date-time))_ (optional): The start of the window on the creation time of the run, inclusive. Required.

- **`endTime`** _(string (date-time))_ (optional): The end of the window on the creation time of the run, exclusive. Required. Must be after `startTime`.

- **`status`** _(SimulationRun.Status)_ (optional): A run status. Counts only the runs in this status.

To learn more, see [SimulationRun.Status](#simulation-run-status).

- **`agentName`** _(string)_ (optional): An agent name. Counts only the runs of the agent with this exact name.

- **`mode`** _(SimulationMode)_ (optional): A conversation mode. Counts only the runs in this mode.

To learn more, see [SimulationMode](#simulation-mode).

**Response fields**

- **`buckets`** _(Array<Counts.Bucket>)_: The buckets that hold at least one run, in ascending order of `bucketStart`. The response does not include empty buckets. Each run is in exactly one bucket, so the sum of the counts is the number of runs in the window.

To learn more, see [Counts.Bucket](#counts-bucket).

- **`interval`** _(duration)_: The width of each bucket. The API chooses the width from the window: the window has at most 60 buckets, and a bucket is at least one minute wide. Use the width to add the empty buckets, with a count of 0.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs:counts" \
  -G \
  --data-urlencode "startTime=$START_TIME" \
  --data-urlencode "endTime=$END_TIME" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "buckets": [
    {
      "bucketStart": "2026-01-15T01:00:00Z",
      "count": "12"
    }
  ],
  "interval": "3600s"
}

```

## Cancel simulation run

`POST /v0/projects/{projectId}/simulation-runs/{simulationRunId}:cancel`

Stops a run that has not finished. When the run is already finished, the call succeeds and has no effect.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`simulationRunId`** _(string)_: The `simulationRunId` path parameter.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs/${SIMULATION_RUN_ID}:cancel" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Confirm simulation source upload

`POST /v0/projects/{projectId}/simulation-runs/{simulationRunId}:confirmSourceUpload`

Confirms that the agent source is uploaded and starts scenario generation. The run goes to `GENERATING`, then to `RUNNING` when the scenarios exist. The call is valid only while the run is `PENDING_UPLOAD`, so a repeated call fails.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`simulationRunId`** _(string)_: The `simulationRunId` path parameter.

**Request body**

- **`codeEntrypoint`** _(string)_ (optional): The entrypoint of the uploaded source, for example `agent.py`.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs/${SIMULATION_RUN_ID}:confirmSourceUpload" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "codeEntrypoint": "agent.py"
  }'

```

**Response**

```json
{}

```

## Get simulation run summary

`GET /v0/projects/{projectId}/simulation-runs/{simulationRunId}/summary`

Returns the graded outcome of a finished run: the pass and fail counts, what went well, what to improve, the flagged issues with suggestions, and the chat history of each job. Returns `FailedPrecondition` while the run is in progress. Returns `NotFound` when the run finished without a summary.

Returns the [SimulationRunSummary](#simulation-run-summary) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`simulationRunId`** _(string)_: The `simulationRunId` path parameter.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/simulation-runs/${SIMULATION_RUN_ID}/summary" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "summary": {
    "passed": 10,
    "failed": 2,
    "goingWell": "The agent names the line item that changed and gives the amount <ref job=\"SRJ_4hVnc8RtKqmW\" item=\"item_4f21a7c9b80e\">rather than describing the invoice in general</ref>, and it offers to send the invoice without being asked.",
    "toImprove": "Treat agreement to discuss cancellation as a question, not as permission to start one. Ask for a yes before any account change.",
    "issues": [
      {
        "description": "The agent began a cancellation after the customer only asked what would happen <ref job=\"SRJ_qp7XwLs2EdBr\" item=\"item_9c3e1d5a72bf\">to the rest of the term</ref>.",
        "suggestion": "Make the account change a separate yes/no step, and record the answer before calling the tool.",
        "label": "Consent"
      }
    ],
    "chatHistory": {
      "SRJ_4hVnc8RtKqmW": {
        "items": [
          {
            "message": {
              "id": "item_4f21a7c9b80e",
              "role": "ASSISTANT",
              "content": [
                {
                  "text": "Your plan stayed the same. The change is session minutes: 4,210 this month against 1,100 last month, at $0.018 a minute. I can send you the invoice."
                }
              ],
              "interrupted": false,
              "extra": {},
              "metrics": {
                "startedSpeakingAt": "2026-01-15T01:31:02.614Z",
                "stoppedSpeakingAt": "2026-01-15T01:31:09.127Z",
                "llmNodeTtft": 0.412,
                "ttsNodeTtfb": 0.238,
                "e2eLatency": 1.18,
                "llmNodeTps": 117.2,
                "llmNodeTtfs": 0.627
              },
              "createdAt": "2026-01-15T01:31:02Z"
            }
          }
        ]
      }
    }
  }
}

```

## Generate scenario from session

`POST /v0/projects/{projectId}/scenarios:generateFromSession`

Generates a scenario (label, instructions, and expectations) from a recorded room session. Use the scenario in the `scenarioGroup` of a later run. The API does not save the scenario: the response is the only copy. The session must have a recorded chat history. Each call runs an LLM on the chat history, so it counts against the scenario-generation quota of the project. A call can take up to about one minute.

Returns the [Scenario](#scenario) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`roomId`** _(string)_ (optional): The ID of the room session (`RM_...`) to generate the scenario from.

- **`region`** _(string)_ (optional): Ignored. The API finds the session recording by project and room.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/scenarios:generateFromSession" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "roomId": "RM_u52jUOHjoTIF"
  }'

```

**Response**

```json
{
  "scenario": {
    "label": "Customer checks on a late order",
    "instructions": "You are a customer whose order 48213 still says processing. Give the order number when asked, and ask when it will arrive.",
    "agentExpectations": "The agent asks for the order number, looks it up, and gives the status and the delivery date.",
    "tags": {},
    "userdata": "{\"orderId\":\"48213\"}",
    "id": "SCN_2bHx6NqWe9Ld"
  }
}

```

## Types

Types used by these endpoints, alongside [the simulation run object](#the-simulation-run-object).

### agent.AgentHandoff

- **`id`** _(string)_: The `id` value.

- **`oldAgentId`** _(string)_: The `oldAgentId` value.

- **`newAgentId`** _(string)_: The `newAgentId` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

### AgentConfigUpdate

- **`id`** _(string)_: The `id` value.

- **`instructions`** _(string)_: The `instructions` value.

- **`toolsAdded`** _(Array<string>)_: The `toolsAdded` value.

- **`toolsRemoved`** _(Array<string>)_: The `toolsRemoved` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

### ChatContent

- **`text`** _(string)_: The `text` value.

### ChatContext

- **`items`** _(Array<ChatItem>)_: The `items` value.

To learn more, see [ChatItem](#chat-item).

### ChatItem

- **`agentConfigUpdate`** _(AgentConfigUpdate)_: The `agentConfigUpdate` value.

At most one of `agentConfigUpdate`, `agentHandoff`, `functionCall`, `functionCallOutput`, and `message` is set.

To learn more, see [AgentConfigUpdate](#agent-config-update).

- **`agentHandoff`** _(agent.AgentHandoff)_: The `agentHandoff` value.

At most one of `agentConfigUpdate`, `agentHandoff`, `functionCall`, `functionCallOutput`, and `message` is set.

To learn more, see [agent.AgentHandoff](#agent-agent-handoff).

- **`functionCall`** _(FunctionCall)_: The `functionCall` value.

At most one of `agentConfigUpdate`, `agentHandoff`, `functionCall`, `functionCallOutput`, and `message` is set.

To learn more, see [FunctionCall](#function-call).

- **`functionCallOutput`** _(FunctionCallOutput)_: The `functionCallOutput` value.

At most one of `agentConfigUpdate`, `agentHandoff`, `functionCall`, `functionCallOutput`, and `message` is set.

To learn more, see [FunctionCallOutput](#function-call-output).

- **`message`** _(ChatMessage)_: The `message` value.

At most one of `agentConfigUpdate`, `agentHandoff`, `functionCall`, `functionCallOutput`, and `message` is set.

To learn more, see [ChatMessage](#chat-message).

### ChatMessage

- **`id`** _(string)_: The `id` value.

- **`role`** _(ChatRole)_: The `role` value.

To learn more, see [ChatRole](#chat-role).

- **`content`** _(Array<ChatContent>)_: The `content` value.

To learn more, see [ChatContent](#chat-content).

- **`interrupted`** _(boolean)_: The `interrupted` value.

- **`transcriptConfidence`** _(number)_: The `transcriptConfidence` value.

- **`extra`** _(Map<string, string>)_: The `extra` value.

- **`metrics`** _(MetricsReport)_: The `metrics` value.

To learn more, see [MetricsReport](#metrics-report).

- **`createdAt`** _(timestamp)_: The `createdAt` value.

### ChatRole

This type has these values:

- `DEVELOPER`
- `SYSTEM`
- `USER`
- `ASSISTANT`

### CI

The pipeline this run came from. Set by the client from its CI environment; absent for runs not started by a pipeline.

- **`provider`** _(string)_ (optional): E.g. `github_actions`

- **`commitSha`** _(string)_ (optional): The `commitSha` value.

- **`ref`** _(string)_ (optional): Branch or tag.

- **`pullRequest`** _(string)_ (optional): The `pullRequest` value.

- **`runUrl`** _(string)_ (optional): Link back to the CI job.

- **`actor`** _(string)_ (optional): The `actor` value.

### Conversation

Audio only.

- **`turnTakingScore`** _(number)_: 0-1.

- **`heardE2eLatencyP50Ms`** _(int32)_: Floor-transfer offset; a gap is > 0, an overlap < 0.

- **`heardE2eLatencyP95Ms`** _(int32)_: The `heardE2eLatencyP95Ms` value.

- **`heardE2eLatencyP99Ms`** _(int32)_: The `heardE2eLatencyP99Ms` value.

- **`timeToYieldMs`** _(integer)_: Agent audio continuing past a barge-in.

- **`eotMispredictionCount`** _(integer)_: Agent started before the caller's turn ended.

- **`overlapRatio`** _(number)_: Overlapping speech / total speech.

- **`overlapSpeechMs`** _(integer)_: Pooling stats for `overlap_ratio`

- **`totalSpeechMs`** _(integer)_: The `totalSpeechMs` value.

- **`awkwardSilenceCount`** _(integer)_: Gaps past the natural-pause threshold.

- **`unansweredTurns`** _(integer)_: The simulated party spoke, the agent never responded.

- **`falseInterruptionCount`** _(integer)_: Needs the RemoteSession; agent paused for a non-interruption.

- **`e2eLatencyMs`** _(integer)_: Needs the RemoteSession; the agent's own claim.

- **`backchannelCount`** _(integer)_: The caller's acknowledgements over the agent's speech.

### Counts.Bucket

- **`bucketStart`** _(timestamp)_: The `bucketStart` value.

- **`count`** _(int64)_: The `count` value.

### EndReason

This type has these values:

- `END_REASON_UNSPECIFIED`
- `END_REASON_SCENARIO_COMPLETED`
- `END_REASON_AGENT_ENDED`
- `END_REASON_INACTIVITY`
- `END_REASON_TURN_LIMIT`
- `END_REASON_EMPTY_RESPONSE`
- `END_REASON_AGENT_ERROR`

### Entity

- **`said`** _(string)_: The entity as the speaker said it.

- **`heard`** _(string)_: The listener's normalized words where it landed; `""` if dropped.

- **`recognized`** _(boolean)_: `heard` with no word errors.

### FailureReason

This type has these values:

- `FAILURE_REASON_UNSPECIFIED`
- `FAILURE_REASON_AGENT_JOIN_TIMEOUT`

### FunctionCall

- **`id`** _(string)_: The `id` value.

- **`callId`** _(string)_: The `callId` value.

- **`arguments`** _(string)_: The `arguments` value.

- **`name`** _(string)_: The `name` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

- **`extra`** _(Map<string, string>)_: Framework and provider metadata, including approval identities and resumable tool/delegation state. Each value is JSON text, including quoted strings. Readers may treat a value that is not valid JSON as a legacy plain string.

### FunctionCallOutput

- **`id`** _(string)_: The `id` value.

- **`name`** _(string)_: The `name` value.

- **`callId`** _(string)_: The `callId` value.

- **`output`** _(string)_: The `output` value.

- **`isError`** _(boolean)_: The `isError` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

### Issue

- **`description`** _(string)_: The `description` value.

- **`suggestion`** _(string)_: The `suggestion` value.

- **`label`** _(string)_: The `label` value.

### Job

- **`id`** _(string)_: The `id` value.

- **`status`** _(Job.Status)_: The `status` value.

To learn more, see [Job.Status](#job-status).

- **`instructions`** _(string)_: The `instructions` value.

- **`error`** _(string)_: The `error` value.

- **`agentExpectations`** _(string)_: The `agentExpectations` value.

- **`label`** _(string)_: The `label` value.

- **`tags`** _(Array<string>)_: The `tags` value.

- **`roomName`** _(string)_: The `roomName` value.

- **`startedAt`** _(timestamp)_: The `startedAt` value.

- **`endedAt`** _(timestamp)_: The `endedAt` value.

- **`roomId`** _(string)_: The `roomId` value.

- **`usage`** _(Job.Usage)_: The `usage` value.

To learn more, see [Job.Usage](#job-usage).

- **`metrics`** _(JobMetrics)_: Quality metrics for this job's call. Unset when the job produced none.

To learn more, see [JobMetrics](#job-metrics).

- **`scenarioId`** _(string)_: The Scenario.id this job ran; empty for generated runs. Every sample of one scenario shares it, so a run's jobs group back into scenarios.

- **`sample`** _(int32)_: 1-based sample of that scenario within the run; always 1 when the run's samples is 1.

- **`failureReason`** _(FailureReason)_: Set on a failed job whose cause is known; error stays the detail.

To learn more, see [FailureReason](#failure-reason).

### Job.Status

This type has these values:

- `STATUS_PENDING`
- `STATUS_RUNNING`
- `STATUS_COMPLETED`
- `STATUS_FAILED`
- `STATUS_CANCELLED`

### Job.Usage

- **`textTurnsCount`** _(int32)_: The `textTurnsCount` value.

- **`audioTurnsCount`** _(int32)_: The `audioTurnsCount` value.

### JobMetrics

- **`taskCompletion`** _(number)_: The scenario verdict as 1/0.

- **`overallScore`** _(number)_: Weighted mean of the judged and heard scores.

- **`stt`** _(STT)_: The `stt` value.

To learn more, see [STT](#stt).

- **`llm`** _(LLM)_: The `llm` value.

To learn more, see [LLM](#llm).

- **`tts`** _(TTS)_: The `tts` value.

To learn more, see [TTS](#tts).

- **`conversation`** _(Conversation)_: The `conversation` value.

To learn more, see [Conversation](#conversation).

- **`turns`** _(Array<Turn>)_: One entry per turn, both speakers.

To learn more, see [Turn](#turn).

- **`judgeModel`** _(string)_: Text judge for judged scores; `""` if none ran.

- **`hasRemoteSession`** _(boolean)_: `false` = waveform-only capture (e.g. SIP)

- **`t0`** _(timestamp)_: Audio only; call start (first speech edge); turn times relative to it.

- **`conciseness`** _(number)_: Judged over the authored dialog (text and audio); needs the text judge. judged {0, 0.5, 1} per agent turn; job = mean.

- **`unnecessaryToolCalls`** _(boolean)_: Whole-call issue flags; `true` = present, absent = not judged.

- **`informationLoss`** _(boolean)_: The `informationLoss` value.

- **`redundantStatements`** _(boolean)_: The `redundantStatements` value.

- **`poorQuestionQuality`** _(boolean)_: The `poorQuestionQuality` value.

- **`conversationProgression`** _(number)_: 0-1, derived from the flags above.

- **`endReason`** _(EndReason)_: How the call ended. A failing end also sets the job's error.

To learn more, see [EndReason](#end-reason).

- **`callerLanguage`** _(string)_: The simulated caller's language, as a language tag: what it spoke or wrote.

- **`callerListenLanguage`** _(string)_: Audio only: the language the caller transcribed the agent in; `""` means `caller_language`.

- **`impairments`** _(SimulationImpairments)_: Audio only: what the caller's audio went through before the agent heard it. Absent for a clean call.

To learn more, see [SimulationImpairments](#simulation-impairments).

### LLM

- **`ttftMs`** _(integer)_: Needs the RemoteSession; time to first token.

- **`ttfsMs`** _(integer)_: Needs the RemoteSession; time to first sentence, the smallest speakable unit.

- **`tokensPerSecond`** _(number)_: Needs the RemoteSession.

### MetricsReport

- **`startedSpeakingAt`** _(timestamp)_: The `startedSpeakingAt` value.

- **`stoppedSpeakingAt`** _(timestamp)_: The `stoppedSpeakingAt` value.

- **`transcriptionDelay`** _(number)_: The `transcriptionDelay` value.

- **`endOfTurnDelay`** _(number)_: The `endOfTurnDelay` value.

- **`onUserTurnCompletedDelay`** _(number)_: The `onUserTurnCompletedDelay` value.

- **`llmNodeTtft`** _(number)_: The `llmNodeTtft` value.

- **`ttsNodeTtfb`** _(number)_: The `ttsNodeTtfb` value.

- **`e2eLatency`** _(number)_: The `e2eLatency` value.

- **`llmNodeTps`** _(number)_: The `llmNodeTps` value.

- **`llmNodeTtfs`** _(number)_: The `llmNodeTtfs` value.

### PresignedPostRequest

- **`url`** _(string)_: The `url` value.

- **`values`** _(Map<string, string>)_: The `values` value.

### RunMetrics

Aggregates over this run's jobs, so a run summary does not have to pull every job and turn. Reuses the JobMetrics group shapes.

- **`scenarioPassRate`** _(number)_: Share of jobs whose scenario verdict passed.

- **`overallScore`** _(number)_: Mean over scored jobs.

- **`stt`** _(STT)_: The `stt` value.

To learn more, see [STT](#stt).

- **`llm`** _(LLM)_: The `llm` value.

To learn more, see [LLM](#llm).

- **`tts`** _(TTS)_: The `tts` value.

To learn more, see [TTS](#tts).

- **`conversation`** _(Conversation)_: The `conversation` value.

To learn more, see [Conversation](#conversation).

- **`conciseness`** _(number)_: Means over the jobs that report them.

- **`conversationProgression`** _(number)_: The `conversationProgression` value.

### SamplingOptions

Runs each scenario more than once, so a flaky sample is distinguishable from a broken scenario. Both fields are required when it is present.

- **`samples`** _(int32)_ (optional): Samples per scenario, > 1. The run holds scenarios × samples jobs, subject to the usual job cap.

- **`passRate`** _(number)_ (optional): The share of a scenario's samples that must pass for that scenario to pass, 0-1. A scenario needs round(rate × samples) of them, so 1 requires every sample and 0.67 of 3 requires 2.

### Scenario

A single scenario, mirroring one entry in a `scenarios.yaml` file. Scenarios are no longer stored server-side; the yaml file is the source of truth.

- **`label`** _(string)_ (optional): The `label` value.

- **`instructions`** _(string)_ (optional): The `instructions` value.

- **`agentExpectations`** _(string)_ (optional): The `agentExpectations` value.

- **`tags`** _(Map<string, string>)_ (optional): Surfaced to the agent under test as SimulationContext scenario tags.

- **`userdata`** _(string)_ (optional): Arbitrary JSON-encoded object, surfaced to the agent under test as SimulationContext userdata (e.g. inputs and benchmark target state).

- **`id`** _(string)_ (optional): SCN_-prefixed guid. Stable across edits to label, instructions, or expectations, so runs of the same scenario can be correlated over time.

### ScenarioGroup

A named group of scenarios, mirroring a whole `scenarios.yaml` file.

- **`name`** _(string)_ (optional): The `name` value.

- **`scenarios`** _(Array<Scenario>)_ (optional): The `scenarios` value.

To learn more, see [Scenario](#scenario).

- **`id`** _(string)_ (optional): SCNG_-prefixed guid. Stable identity of the scenarios file, independent of its name.

### SimulationImpairments

What the simulated caller's audio went through before the agent heard it.

- **`backgroundNoise`** _(boolean)_: The `backgroundNoise` value.

- **`lowQualityMicrophone`** _(boolean)_: The `lowQualityMicrophone` value.

- **`packetLoss`** _(boolean)_: The `packetLoss` value.

### SimulationMode

How the simulated user interacts with the agent under test.

This type has these values:

- `SIMULATION_MODE_UNSPECIFIED`
- `SIMULATION_MODE_TEXT`
- `SIMULATION_MODE_AUDIO`

### SimulationRun.Status

This type has these values:

- `STATUS_PENDING_UPLOAD`
- `STATUS_GENERATING`
- `STATUS_RUNNING`
- `STATUS_SUMMARIZING`
- `STATUS_COMPLETED`
- `STATUS_FAILED`
- `STATUS_CANCELLED`

### SimulationRun.Usage

- **`textTurnsCount`** _(int32)_: The `textTurnsCount` value.

- **`audioTurnsCount`** _(int32)_: The `audioTurnsCount` value.

### SimulationRunSummary

- **`passed`** _(int32)_: The `passed` value.

- **`failed`** _(int32)_: The `failed` value.

- **`goingWell`** _(string)_: The `goingWell` value.

- **`toImprove`** _(string)_: The `toImprove` value.

- **`issues`** _(Array<Issue>)_: The `issues` value.

To learn more, see [Issue](#issue).

- **`chatHistory`** _(Map<string, ChatContext>)_: The `chatHistory` value.

To learn more, see [ChatContext](#chat-context).

### STT

The agent's perception of the caller. Audio only.

- **`wer`** _(number)_: Needs the RemoteSession; `word_errors` / words.

- **`words`** _(integer)_: Needs the RemoteSession.

- **`wordErrors`** _(integer)_: Needs the RemoteSession.

- **`cer`** _(number)_: Needs the RemoteSession; `char_errors` / chars.

- **`chars`** _(integer)_: Needs the RemoteSession.

- **`charErrors`** _(integer)_: Needs the RemoteSession.

- **`sttDelayMs`** _(integer)_: Needs the RemoteSession; agent-reported STT/endpointing delay.

- **`entityRecognition`** _(number)_: Key entities (names, IDs, amounts) the caller said. Needs the text judge. recognized / uttered.

- **`entitiesUttered`** _(integer)_: The `entitiesUttered` value.

- **`entitiesRecognized`** _(integer)_: The `entitiesRecognized` value.

- **`entityRecall`** _(number)_: Retention: an entity is acquired at the first saying heard right, and these count only the sayings after that, so recall separates keeping an entity from ever getting it. `acquired_recognized` / `acquired_uttered`

- **`entitiesAcquiredUttered`** _(integer)_: The `entitiesAcquiredUttered` value.

- **`entitiesAcquiredRecognized`** _(integer)_: The `entitiesAcquiredRecognized` value.

### TTS

The agent's voice. Audio only.

- **`ttfbMs`** _(integer)_: Needs the RemoteSession; provider byte-level TTFB.

- **`wer`** _(number)_: Needs the RemoteSession; `word_errors` / words.

- **`words`** _(integer)_: Needs the RemoteSession.

- **`wordErrors`** _(integer)_: Needs the RemoteSession.

- **`cer`** _(number)_: Needs the RemoteSession; `char_errors` / chars.

- **`chars`** _(integer)_: Needs the RemoteSession.

- **`charErrors`** _(integer)_: Needs the RemoteSession.

- **`entityRecognition`** _(number)_: Key entities the agent said, as the caller heard them. Needs the text judge. recognized / uttered.

- **`entitiesUttered`** _(integer)_: The `entitiesUttered` value.

- **`entitiesRecognized`** _(integer)_: The `entitiesRecognized` value.

- **`entityRecall`** _(number)_: `acquired_recognized` / `acquired_uttered`

- **`entitiesAcquiredUttered`** _(integer)_: The `entitiesAcquiredUttered` value.

- **`entitiesAcquiredRecognized`** _(integer)_: The `entitiesAcquiredRecognized` value.

### Turn

Rows exist for text and audio. The groups above hold the means and pools over these; anything not measured for a turn stays unset.

- **`index`** _(integer)_: 1-based, conversation order.

- **`role`** _(ChatRole)_: ASSISTANT = the agent under test, USER = simulator persona.

To learn more, see [ChatRole](#chat-role).

- **`text`** _(string)_: The words the judges read for this turn: the speaker's own, or as the other side heard them when those are unknown (the agent's, without a RemoteSession).

- **`startMs`** _(integer)_: Audio only; relative to t0; unset if the turn could not be aligned to the audio.

- **`endMs`** _(integer)_: Audio only.

- **`sttDelayMs`** _(integer)_: Needs the RemoteSession.

- **`llmTtftMs`** _(integer)_: Needs the RemoteSession.

- **`llmTtfsMs`** _(integer)_: Needs the RemoteSession.

- **`llmTps`** _(number)_: Needs the RemoteSession.

- **`ttsTtfbMs`** _(integer)_: Needs the RemoteSession.

- **`e2eLatencyMs`** _(integer)_: Needs the RemoteSession.

- **`heardE2eLatencyMs`** _(int32)_: The `heardE2eLatencyMs` value.

- **`timeToYieldMs`** _(integer)_: The `timeToYieldMs` value.

- **`turnTakingScore`** _(number)_: The `turnTakingScore` value.

- **`conciseness`** _(number)_: Needs the text judge.

- **`eotMisprediction`** _(boolean)_: The `eotMisprediction` value.

- **`awkwardSilence`** _(boolean)_: The `awkwardSilence` value.

- **`unanswered`** _(boolean)_: The `unanswered` value.

- **`entities`** _(Array<Entity>)_: Audio only; needs the text judge. One per saying of a key entity in this turn, in order, as the other side heard it. Matched over the whole call's transcript, so a saying spanning turns sits on its first, and which of an entity's repeated sayings was heard is the alignment's best guess.

To learn more, see [Entity](#entity).

- **`itemId`** _(string)_: The agent's chat item id for the first message this turn holds, as its stored transcript carries it; `""` without a RemoteSession.
