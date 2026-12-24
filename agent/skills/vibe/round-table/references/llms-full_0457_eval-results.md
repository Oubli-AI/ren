
## Eval results

## Overview

Eval results show how the sessions of your agents scored on your [evals](https://docs.livekit.io/reference/api/projects/evals.md). For how to read the results, see [Review results](https://docs.livekit.io/testing/evals/review.md).

[Get eval results](#get-eval-results) returns the totals for a time range, with a breakdown by eval, eval version, and agent. [List eval sessions](#list-eval-sessions) lists the sessions that LiveKit scored, with the result of each eval. [List failure patterns](#list-failure-patterns) groups the failures of your evals by the meaning of their reasons. Use it to find the failures that repeat. For the results of one session, with the answer of each judge, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#get-session-evals).

Getting eval results needs the Read role on the project. Listing eval sessions and failure patterns needs the Admin role.

LiveKit scores and labels a session only from its recording. When user data recording is off for the project, a request with no filter that finds nothing returns `400` with an `ObservabilityDisabled` detail. Turning recording off doesn't delete existing results. To learn more about user data recording, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#overview).

These endpoints read the last 7 days unless you set a range. Eval results and failure patterns can cover at most 60 days, and eval sessions at most 30 days. Eval results and eval sessions don't include simulated sessions. LiveKit updates the failure patterns once a day.

To call these endpoints from the CLI, use the `lk analytics evals`, `lk analytics eval-sessions`, and `lk analytics failure-patterns` commands, for example `lk analytics evals --since 30d`.

## Get eval results

`GET /v0/projects/{projectId}/eval-results`

Returns the eval results of a project over a time range: the totals, one item for each eval, eval version and agent, and the error codes. An eval is a set of criteria that LiveKit checks on each finished live session of the agents of a project. This is the data that the evals page of LiveKit Cloud shows.

Each count is a number of sessions. The range selects sessions by their end time, and expands to whole 5-minute periods. Simulated sessions are not included.

When `range.startTime` is unset, the range starts 7 days before its end. A session that ends at `range.endTime` is included, unless `range.endTime` is on a 5-minute boundary. The range can be at most 60 days.

Errors: a range longer than 60 days, a range whose `startTime` is not before its `endTime`, or more than 25 entries in `agentNames`, `evalIds`, `intentIds`, or `outcomeIds` returns `InvalidArgument`. A read with no filter that counts no sessions while user data recording is off returns `FailedPrecondition` with an `ObservabilityDisabled` detail: LiveKit scores a session only from its recording.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`agentNames`** _(Array<string>)_ (optional): The names of agents. Returns only the sessions of these agents. When empty, returns the sessions of every agent. The maximum is 25.

- **`evalIds`** _(Array<string>)_ (optional): The IDs of evals (`EVAL_...`). Returns only the results of these evals. When it has exactly one ID, the response has `criteria`. The maximum is 25.

- **`intentIds`** _(Array<string>)_ (optional): The IDs of intents (`LBL_...`). Returns only the sessions with one of these intents. `other` matches the sessions that no intent matched, and an empty string matches the sessions that have no intent. The maximum is 25.

- **`outcomeIds`** _(Array<string>)_ (optional): The IDs of outcomes (`LBL_...`). Returns only the sessions with one of these outcomes. `other` and an empty string match as in `intentIds`. The maximum is 25.

**Response fields**

- **`summary`** _(EvalTotals)_: The totals of the range.

To learn more, see [EvalTotals](#eval-totals).

- **`previousSummary`** _(EvalTotals)_: The totals of the period of the same length just before the range. Unset when that period starts more than 60 days ago, because LiveKit keeps eval results for 60 days.

To learn more, see [EvalTotals](#eval-totals).

- **`evals`** _(Array<EvalResult>)_: One item for each eval with results in the range, by `evalId`.

To learn more, see [EvalResult](#eval-result).

- **`versions`** _(Array<EvalVersionResult>)_: One item for each version of each eval with results in the range, by `evalId`, then by `firstEndedAt`.

To learn more, see [EvalVersionResult](#eval-version-result).

- **`criteria`** _(Array<EvalCriterionResult>)_: The criteria of the eval in `evalIds`, the most failed first. Empty unless `evalIds` has exactly one ID. The maximum is 50.

To learn more, see [EvalCriterionResult](#eval-criterion-result).

- **`criteriaTotal`** _(int64)_: The number of criteria with results in the range. When it is more than the number of items in `criteria`, the list is cut.

- **`agents`** _(Array<EvalAgentResult>)_: One item for each agent, the most sessions first, then by `agentName`.

To learn more, see [EvalAgentResult](#eval-agent-result).

- **`errors`** _(Array<EvalErrorCount>)_: One item for each eval and error code, the most sessions first.

To learn more, see [EvalErrorCount](#eval-error-count).

- **`evalNamesUnavailable`** _(boolean)_: True when LiveKit could not read the names of the evals. The counts are complete, and each `name` is empty.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/eval-results" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "summary": {
    "sessions": "186",
    "pass": "158",
    "fail": "19",
    "undecided": "4",
    "notApplicable": "0",
    "errors": "5",
    "failedSessions": "19",
    "judgedSessions": "181"
  },
  "previousSummary": {
    "sessions": "171",
    "pass": "139",
    "fail": "22",
    "undecided": "6",
    "notApplicable": "0",
    "errors": "4",
    "failedSessions": "22",
    "judgedSessions": "167"
  },
  "evals": [
    {
      "evalId": "EVAL_7mQx2KpR9vWb",
      "name": "Confirms the order number",
      "deleted": false,
      "pass": "158",
      "fail": "19",
      "undecided": "4",
      "notApplicable": "0",
      "errors": "5"
    }
  ],
  "versions": [
    {
      "evalId": "EVAL_7mQx2KpR9vWb",
      "evalVersion": "fe58c13c1e122cec19456ba3d3dcc3e2a0dfb31356588dd5403a782d8e26f676",
      "firstEndedAt": "2026-01-12T16:41:07Z",
      "lastEndedAt": "2026-01-15T01:43:12Z",
      "pass": "158",
      "fail": "19",
      "undecided": "4",
      "notApplicable": "0",
      "errors": "5"
    }
  ],
  "criteria": [
    {
      "evalId": "EVAL_7mQx2KpR9vWb",
      "criterionId": "confirmed_order_number",
      "pass": "160",
      "fail": "17",
      "undecided": "4",
      "notApplicable": "0",
      "errors": "5",
      "failInFailedEval": "17"
    }
  ],
  "criteriaTotal": "2",
  "agents": [
    {
      "agentName": "support-agent",
      "sessions": "186",
      "pass": "158",
      "fail": "19",
      "undecided": "4",
      "notApplicable": "0",
      "errors": "5"
    }
  ],
  "errors": [
    {
      "evalId": "EVAL_7mQx2KpR9vWb",
      "errorCode": "judge_timeout",
      "sessions": "5"
    }
  ],
  "evalNamesUnavailable": false
}

```

## List eval sessions

`GET /v0/projects/{projectId}/eval-sessions`

Lists the agent sessions that LiveKit scored with evals or labeled, newest session end first. An eval is a set of criteria that LiveKit checks on each finished live session. Each item is one agent job in a session, with the result of each eval. These are the sessions that the evals page of the dashboard lists when you select a result.

With no `evalId`, `verdict` or `criterionId`, each item has the verdict and score of every eval that scored the session, and a session that LiveKit only labeled has no evals. With `evalId` or `verdict`, each item has one eval and the IDs of the criteria that it failed. With `criterionId`, each item has the answer to that criterion and the answers of its judges. To get the failure reasons, call `GetSessionEvals`.

The range selects sessions by their end time, and expands to whole 5-minute periods. A session that ends at `range.endTime` is included, unless `range.endTime` is on a 5-minute boundary. When `range.startTime` is unset, the range starts 7 days before its end. The range can be at most 30 days. Simulated sessions are not included.

Errors: a range longer than 30 days, a range whose `startTime` is not before its `endTime`, more than 25 entries in `agentNames`, `intentIds`, or `outcomeIds`, a `criterionId` without an `evalId` or with a `verdict`, or a cursor from another request returns `InvalidArgument`. A read with no filter that returns no sessions while user data recording is off returns the `ObservabilityDisabled` error.

Returns a list of [EvalSession](#eval-session) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`evalId`** _(string)_ (optional): The ID of an eval (`EVAL_...`). Returns only the sessions that this eval scored, one item for each agent job.

- **`verdict`** _(EvalVerdict)_ (optional): A verdict. Returns only the eval results with this verdict, one item for each session and eval. `EVAL_VERDICT_UNSPECIFIED` returns every verdict.

To learn more, see [EvalVerdict](https://docs.livekit.io/reference/api/projects/sessions/observability.md#eval-verdict).

- **`criterionId`** _(string)_ (optional): The ID of a criterion in the definition of the eval in `evalId`. Returns only the sessions in which the eval failed this criterion. Needs `evalId`, and takes no `verdict`.

- **`agentNames`** _(Array<string>)_ (optional): The names of agents. Returns only the sessions of these agents. When empty, returns the sessions of every agent. The maximum is 25.

- **`intentIds`** _(Array<string>)_ (optional): The IDs of intents (`LBL_...`). Returns only the sessions with one of these intents. `other` matches the sessions that no intent matched, and an empty string matches the sessions that have no intent. The maximum is 25.

- **`outcomeIds`** _(Array<string>)_ (optional): The IDs of outcomes (`LBL_...`). Returns only the sessions with one of these outcomes. `other` and an empty string match as in `intentIds`. The maximum is 25.

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`sortOrder`** _(SortOrder)_ (optional): The sort direction of the session end times. Defaults to descending (newest first).

To learn more, see [SortOrder](https://docs.livekit.io/reference/api/projects/sessions.md#sort-order).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/eval-sessions" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "sessionId": "RM_u52jUOHjoTIF",
      "jobId": "AJ_3kPq8vRtNmXw",
      "agentName": "support-agent",
      "agentVersion": "20260114221530",
      "endedAt": "2026-01-15T01:43:12Z",
      "intentId": "LBL_4nTd8WqLs2Xc",
      "outcomeId": "LBL_9hRk3VmPz6Jy",
      "evals": [
        {
          "evalId": "EVAL_7mQx2KpR9vWb",
          "evalVersion": "fe58c13c1e122cec19456ba3d3dcc3e2a0dfb31356588dd5403a782d8e26f676",
          "verdict": "EVAL_VERDICT_PASS",
          "score": 1,
          "errorCode": "",
          "failedCriterionIds": [],
          "criterionAnswer": "",
          "judgeAnswers": []
        }
      ]
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## List failure patterns

`GET /v0/projects/{projectId}/failure-patterns`

Lists the failure patterns of a project, in categories, the most failures first. A failure is a criterion that failed in a failed eval, or a question that the judges could not decide in any eval, with the reason that LiveKit wrote from the transcript. Each reason blames the agent or the eval, and each pattern has the `cause` that most of its failures blame. LiveKit groups the failures of a project into patterns by the meaning of their reasons, and names each pattern from its reasons. A category holds the patterns whose names mean nearly the same thing. These are the patterns that the evals page of the dashboard shows.

LiveKit updates the patterns once a day. A failure that arrives after the update has no pattern until the next update. The patterns are those of the whole project. The range and the filters select the failures that each pattern counts and lists. A criterion that failed in an eval that passed has no reason, so it is not a failure.

The range selects failures by the end time of their session. When `range.startTime` is unset, the range starts 7 days before its end. The range can be at most 60 days.

Errors: a range longer than 60 days, a range whose `startTime` is not before its `endTime`, more than 25 entries in `evalIds`, `evalVersions`, `agentNames`, `intentIds`, or `outcomeIds`, a `query` longer than 500 characters, or a `dimensions` other than 2 or 3 returns `InvalidArgument`. Too many reads with a `query` in a short time return `ResourceExhausted`. Retry after a moment. A read with no filter and no `query` that returns no failures while user data recording is off returns the `ObservabilityDisabled` error.

Returns a list of [FailurePatternCategory](#failure-pattern-category) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`evalIds`** _(Array<string>)_ (optional): The IDs of evals (`EVAL_...`). Returns only the failures of these evals. The maximum is 25.

- **`evalVersions`** _(Array<string>)_ (optional): The hashes of eval versions, as `evalVersion` of an eval result. Returns only the failures of these versions. The maximum is 25.

- **`agentNames`** _(Array<string>)_ (optional): The names of agents. Returns only the failures of the sessions of these agents. When empty, returns the failures of every agent. The maximum is 25.

- **`intentIds`** _(Array<string>)_ (optional): The IDs of intents (`LBL_...`). Returns only the failures of the sessions with one of these intents. `other` matches the sessions that no intent matched, and an empty string matches the sessions that have no intent. The maximum is 25.

- **`outcomeIds`** _(Array<string>)_ (optional): The IDs of outcomes (`LBL_...`). Returns only the failures of the sessions with one of these outcomes. `other` and an empty string match as in `intentIds`. The maximum is 25.

- **`query`** _(string)_ (optional): A search in natural language, such as `the agent did not confirm the date`. Returns only the failures whose reasons are closest in meaning to the search, at most 200. It does not change `failureCount` or `previousFailureCount`. At most 500 characters.

- **`dimensions`** _(integer)_ (optional): The number of coordinates of each position on the failure map: 2 or 3. Defaults to 2.

- **`includeUnpatterned`** _(boolean)_ (optional): When `true`, the response lists the newest failures that have no pattern in `unpatterned.failures`.

- **`failuresPerPattern`** _(integer)_ (optional): The most failures to list for each pattern, and in `unpatterned.failures`, newest first. Defaults to 10. At most 2000. It doesn't change the counts.

**Other response fields**

- **`failureCount`** _(int64)_: The number of failures in the range, with a pattern or not.

- **`previousFailureCount`** _(int64)_: The number of failures in the period of the same length just before the range.

- **`unpatterned`** _(UnpatternedFailures)_: The failures in the range that have no pattern.

To learn more, see [UnpatternedFailures](#unpatterned-failures).

- **`searchTruncated`** _(boolean)_: True when `query` matched more failures than a search reads. The response then has only the closest matches.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/failure-patterns" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "name": "Order number not read back",
      "description": "The agent gave the order status without repeating the order number to the caller.",
      "patterns": [
        {
          "id": "FC_3vKq8NdTw2Lm",
          "mergedIds": [
            "FC_3vKq8NdTw2Lm"
          ],
          "name": "Order number not read back",
          "description": "The agent gave the order status without repeating the order number to the caller.",
          "failureCount": "17",
          "previousFailureCount": "22",
          "lastFailureAt": "2026-01-15T01:43:12Z",
          "stale": false,
          "position": [
            0.42,
            -1.17
          ],
          "cohesion": 0.86,
          "failures": [
            {
              "sessionId": "RM_u52jUOHjoTIF",
              "evalId": "EVAL_7mQx2KpR9vWb",
              "criterionId": "confirmed_order_number",
              "attemptId": "ATT_9pWn4RxKc7Hd",
              "failureReason": "The agent said \"your order shipped yesterday\" without repeating the order number first.",
              "failureItemId": "item_f427976e3539",
              "endedAt": "2026-01-15T01:43:12Z",
              "position": [
                0.39,
                -1.21
              ],
              "agentName": "support-agent",
              "cause": "FAILURE_CAUSE_AGENT"
            }
          ],
          "cause": "FAILURE_CAUSE_AGENT"
        }
      ]
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  },
  "failureCount": "19",
  "previousFailureCount": "24",
  "unpatterned": {
    "count": "2",
    "failures": []
  },
  "searchTruncated": false
}

```

## Types

Types used by these endpoints.

### EvalAgentResult

The eval results of one agent over a time range. Each count is a number of sessions, summed over the evals.

- **`agentName`** _(string)_: The agent name.

- **`sessions`** _(int64)_: The number of sessions of the agent with at least one eval result.

- **`pass`** _(int64)_: The number of sessions in which an eval passed.

- **`fail`** _(int64)_: The number of sessions in which an eval failed.

- **`undecided`** _(int64)_: The number of sessions in which the judge could not decide an eval.

- **`notApplicable`** _(int64)_: The number of sessions to which an eval did not apply.

- **`errors`** _(int64)_: The number of sessions in which an eval failed with an error.

### EvalCriterionResult

The results of one criterion of an eval over a time range. Each count is a number of sessions.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`criterionId`** _(string)_: The ID of the criterion in the definition of the eval.

- **`pass`** _(int64)_: The number of sessions in which the criterion passed.

- **`fail`** _(int64)_: The number of sessions in which the criterion failed.

- **`undecided`** _(int64)_: The number of sessions in which the judge could not decide the criterion.

- **`notApplicable`** _(int64)_: The number of sessions to which the criterion did not apply.

- **`errors`** _(int64)_: The number of sessions in which the criterion failed with an error.

- **`failInFailedEval`** _(int64)_: The number of sessions in which the criterion failed and the eval failed.

### EvalErrorCount

The sessions in which one eval failed with one error code.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`errorCode`** _(string)_: The error code, such as `judge_timeout`.

- **`sessions`** _(int64)_: The number of sessions.

### EvalFailure

One criterion that failed in a failed eval on a session, or one question that the judges could not decide, as `ListFailurePatterns` returns it.

- **`sessionId`** _(string)_: The session ID (`RM_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`criterionId`** _(string)_: The ID of the criterion in the definition of the eval.

- **`attemptId`** _(string)_: The ID of the scoring attempt that failed the criterion.

- **`failureReason`** _(string)_: Why the criterion failed, or why the judges could not decide. LiveKit writes it from the transcript, so it can quote the user or the agent.

- **`failureItemId`** _(string)_: The ID of the transcript item that the failure reason is about. Empty when no single item applies.

- **`endedAt`** _(timestamp)_: The time that the session ended.

- **`position`** _(Array<number>)_: The position of the failure on the failure map, with one coordinate for each of the `dimensions` of the request. Empty for a failure that LiveKit cannot place.

- **`agentName`** _(string)_: The name of the agent that ran the session.

- **`cause`** _(FailureCause)_: What the failure reason blames.

To learn more, see [FailureCause](#failure-cause).

### EvalResult

The results of one eval over a time range. Each count is a number of sessions.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`name`** _(string)_: The name of the eval. Empty when `evalNamesUnavailable` is `true`.

- **`deleted`** _(boolean)_: True when the eval is deleted. A deleted eval keeps its results.

- **`pass`** _(int64)_: The number of sessions in which the eval passed.

- **`fail`** _(int64)_: The number of sessions in which the eval failed.

- **`undecided`** _(int64)_: The number of sessions in which the judge could not decide the eval.

- **`notApplicable`** _(int64)_: The number of sessions to which the eval did not apply.

- **`errors`** _(int64)_: The number of sessions in which the eval failed with an error.

### EvalSession

One agent job in a session, with its eval results, as `ListEvalSessions` returns it.

- **`sessionId`** _(string)_: The session ID (`RM_...`).

- **`jobId`** _(string)_: The ID of the agent job (`AJ_...`).

- **`agentName`** _(string)_: The name of the agent that ran the job.

- **`agentVersion`** _(string)_: The version of the agent that ran the job.

- **`endedAt`** _(timestamp)_: The time that the session ended.

- **`intentId`** _(string)_: The ID of the intent that LiveKit assigned to the job (`LBL_...`). `other` when no intent matched, and empty when LiveKit did not label the job.

- **`outcomeId`** _(string)_: The ID of the outcome that LiveKit assigned to the job (`LBL_...`). `other` when no outcome matched, and empty when LiveKit did not label the job.

- **`evals`** _(Array<EvalSessionResult>)_: The eval results of the job, by `evalId`. Empty for a job that LiveKit only labeled.

To learn more, see [EvalSessionResult](#eval-session-result).

### EvalSessionResult

The result of one eval on one agent job, as `ListEvalSessions` returns it.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`evalVersion`** _(string)_: The hash of the eval version that scored the job.

- **`verdict`** _(EvalVerdict)_: The verdict of the eval.

To learn more, see [EvalVerdict](https://docs.livekit.io/reference/api/projects/sessions/observability.md#eval-verdict).

- **`score`** _(number)_: The score of the eval, from 0 to 1. Unset when the eval has no score.

- **`errorCode`** _(string)_: Why the eval did not run to the end. Empty unless `verdict` is `EVAL_VERDICT_ERROR`.

- **`failedCriterionIds`** _(Array<string>)_: The IDs of the criteria that the eval failed, sorted. Set only when the request has `evalId` or `verdict`, and no `criterionId`.

- **`criterionAnswer`** _(string)_: The answer to the criterion in `criterionId`. Set only when the request has `criterionId`. Empty for a `rule` criterion: a rule has no judge answer, and every listed session failed it.

- **`judgeAnswers`** _(Array<string>)_: The answers of the judges to the criterion in `criterionId`, by judge. A judge with no answer has its outcome, such as `refused`. Set only when the request has `criterionId`.

### EvalTotals

The eval totals of a time range. Each count is a number of sessions.

- **`sessions`** _(int64)_: The number of sessions with at least one eval result.

- **`pass`** _(int64)_: The number of sessions in which an eval passed, summed over the evals.

- **`fail`** _(int64)_: The number of sessions in which an eval failed, summed over the evals.

- **`undecided`** _(int64)_: The number of sessions in which the judge could not decide an eval, summed over the evals.

- **`notApplicable`** _(int64)_: The number of sessions to which an eval did not apply, summed over the evals.

- **`errors`** _(int64)_: The number of sessions in which an eval failed with an error, such as a judge timeout, summed over the evals.

- **`failedSessions`** _(int64)_: The number of sessions in which at least one eval failed.

- **`judgedSessions`** _(int64)_: The number of sessions in which at least one eval has a result that is not an error.

### EvalVersionResult

The results of one version of an eval over a time range. A version is the hash of the fields of a revision that change its scores.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`evalVersion`** _(string)_: The hash of the version.

- **`firstEndedAt`** _(timestamp)_: The end time of the first session in the range that this version scored.

- **`lastEndedAt`** _(timestamp)_: The end time of the last session in the range that this version scored.

- **`pass`** _(int64)_: The number of sessions in which the version passed.

- **`fail`** _(int64)_: The number of sessions in which the version failed.

- **`undecided`** _(int64)_: The number of sessions in which the judge could not decide the version.

- **`notApplicable`** _(int64)_: The number of sessions to which the version did not apply.

- **`errors`** _(int64)_: The number of sessions in which the version failed with an error.

### FailureCause

What a failure reason blames.

This type has these values:

- `FAILURE_CAUSE_UNSPECIFIED`
- `FAILURE_CAUSE_AGENT`
- `FAILURE_CAUSE_EVAL`

### FailurePattern

A group of failures whose reasons have a similar meaning. A failure is a criterion that failed in a failed eval, or a question that the judges could not decide.

- **`id`** _(string)_: The ID of the pattern. When the API merges patterns whose centers are close, it is the ID of the largest pattern.

- **`mergedIds`** _(Array<string>)_: The IDs of all the patterns that the API merged into this pattern, including `id`.

- **`name`** _(string)_: The name of the pattern. LiveKit writes it from the failure reasons, so it can quote the user or the agent.

- **`description`** _(string)_: The description of the pattern. LiveKit writes it as it writes `name`.

- **`failureCount`** _(int64)_: The number of failures of the pattern in the range.

- **`previousFailureCount`** _(int64)_: The number of failures of the pattern in the period of the same length just before the range. Unset when LiveKit did not group that whole period, or when the request has a `query`.

- **`lastFailureAt`** _(timestamp)_: The time of the newest failure of the pattern at the last update, for any range and filter.

- **`stale`** _(boolean)_: When `true`, no new failure joined the pattern for a long time.

- **`position`** _(Array<number>)_: The position of the pattern on the failure map, with one coordinate for each of the `dimensions` of the request.

- **`cohesion`** _(number)_: How similar the failures of the pattern are: their mean cosine similarity to its center, from 0 to 1. A new failure joins a pattern at a similarity of 0.78 or more, so the failures of a pattern below 0.78 are only loosely related.

- **`failures`** _(Array<EvalFailure>)_: The newest failures of the pattern in the range, newest first, at most `failuresPerPattern`. The response lists at most 2000 failures, divided equally between the patterns. Thus, a pattern can list fewer failures than `failureCount`.

To learn more, see [EvalFailure](#eval-failure).

- **`cause`** _(FailureCause)_: What most of the failures of the pattern blame. Unspecified when as many blame the agent as the eval, or when the failures have no cause.

To learn more, see [FailureCause](#failure-cause).

### FailurePatternCategory

A group of failure patterns whose names mean nearly the same thing, as `ListFailurePatterns` returns it.

- **`name`** _(string)_: The name of the category. LiveKit writes it from the failure reasons, so it can quote the user or the agent. A category with one pattern has the name of that pattern.

- **`description`** _(string)_: The description of the category. LiveKit writes it as it writes `name`.

- **`patterns`** _(Array<FailurePattern>)_: The patterns of the category, the most failures first.

To learn more, see [FailurePattern](#failure-pattern).

### UnpatternedFailures

The failures in the range that have no pattern, such as a failure that arrived after the last update of the patterns.

- **`count`** _(int64)_: The number of failures in the range that have no pattern. With a `query`, only the matches count.

- **`failures`** _(Array<EvalFailure>)_: The newest of the failures that `count` counts, newest first, at most `failuresPerPattern`. Empty unless the request sets `includeUnpatterned`.

To learn more, see [EvalFailure](#eval-failure).
