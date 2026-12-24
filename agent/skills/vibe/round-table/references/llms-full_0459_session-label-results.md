
## Session label results

## Overview

Session label results count the sessions of your agents by [session label](https://docs.livekit.io/reference/api/projects/session-labels.md) over a time range. The response counts the sessions with each intent, each outcome, and each pair of intent and outcome. It also has the [eval](https://docs.livekit.io/reference/api/projects/evals.md) results of the sessions with each label. For how to use the counts, see [Use intent and outcome labels](https://docs.livekit.io/testing/evals/review.md#use-labels).

This endpoint needs the Read role on the project.

LiveKit scores and labels a session only from its recording. When user data recording is off for the project, a request with no filter that finds no sessions returns `400` with an `ObservabilityDisabled` detail. Turning recording off doesn't delete existing results. To learn more about user data recording, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#overview).

The endpoint reads the last 7 days unless you set a range. The range can be at most 60 days. The results don't include simulated sessions.

To call this endpoint from the CLI, use the `lk analytics labels` command, for example `lk analytics labels --since 30d`.

## Get session label results

`GET /v0/projects/{projectId}/session-label-results`

Returns the session labels of a project over a time range: the number of sessions with each intent and each outcome, the number of sessions with each pair of intent and outcome, and the eval results of the sessions with each label. A session label is an intent (what the user wanted) or an outcome (how the session ended) that LiveKit assigns to each finished live session.

The eval results name each eval by its ID only. To get the names, call `GetEvalResults` and read `evals`, or call `ListEvals`.

The range selects sessions by their end time, and expands to whole 5-minute periods. Simulated sessions are not included.

When `range.startTime` is unset, the range starts 7 days before its end. A session that ends at `range.endTime` is included, unless `range.endTime` is on a 5-minute boundary. The range can be at most 60 days.

Errors: a range longer than 60 days, a range whose `startTime` is not before its `endTime`, or more than 25 entries in `agentNames`, `evalIds`, `intentIds`, or `outcomeIds` returns `InvalidArgument`. A read with no filter that counts no sessions while user data recording is off returns `FailedPrecondition` with an `ObservabilityDisabled` detail: LiveKit labels a session only from its recording.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`agentNames`** _(Array<string>)_ (optional): The names of agents. Returns only the sessions of these agents. When empty, returns the sessions of every agent. The maximum is 25.

- **`evalIds`** _(Array<string>)_ (optional): The IDs of evals (`EVAL_...`). Returns only the results of these evals. It narrows `evals` and `totals`, and does not change the other fields. The maximum is 25.

- **`intentIds`** _(Array<string>)_ (optional): The IDs of intents (`LBL_...`). Returns only the sessions with one of these intents. `other` matches the sessions that no intent matched, and an empty string matches the sessions that have no intent. The maximum is 25.

- **`outcomeIds`** _(Array<string>)_ (optional): The IDs of outcomes (`LBL_...`). Returns only the sessions with one of these outcomes. `other` and an empty string match as in `intentIds`. The maximum is 25.

**Response fields**

- **`intents`** _(Array<SessionLabelCount>)_: One item for each intent, the most sessions first, then by `labelId`.

To learn more, see [SessionLabelCount](#session-label-count).

- **`outcomes`** _(Array<SessionLabelCount>)_: One item for each outcome, the most sessions first, then by `labelId`.

To learn more, see [SessionLabelCount](#session-label-count).

- **`flows`** _(Array<SessionLabelFlow>)_: One item for each pair of intent and outcome, the most sessions first.

To learn more, see [SessionLabelFlow](#session-label-flow).

- **`evals`** _(Array<SessionLabelEvalResult>)_: The eval results of the sessions with each label: the intents first, then the outcomes, each by `labelId` and then by `evalId`.

To learn more, see [SessionLabelEvalResult](#session-label-eval-result).

- **`labelNamesUnavailable`** _(boolean)_: True when LiveKit could not read the names of the labels. The counts are complete, and each `name` is empty.

- **`totals`** _(Array<SessionLabelTotal>)_: The eval outcome of the sessions with each label, over the evals in `evalIds`, or every eval when it is empty: the intents first, then the outcomes, each the most sessions first, then by `labelId`.

To learn more, see [SessionLabelTotal](#session-label-total).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-label-results" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "intents": [
    {
      "labelId": "LBL_4nTd8WqLs2Xc",
      "name": "Order status",
      "rating": "SESSION_LABEL_RATING_UNSPECIFIED",
      "deleted": false,
      "sessions": "231",
      "share": 0.5607
    }
  ],
  "outcomes": [
    {
      "labelId": "LBL_9hRk3VmPz6Jy",
      "name": "Resolved",
      "rating": "SESSION_LABEL_RATING_GOOD",
      "deleted": false,
      "sessions": "298",
      "share": 0.7233
    }
  ],
  "flows": [
    {
      "intentId": "LBL_4nTd8WqLs2Xc",
      "outcomeId": "LBL_9hRk3VmPz6Jy",
      "sessions": "204"
    }
  ],
  "evals": [
    {
      "kind": "SESSION_LABEL_KIND_INTENT",
      "labelId": "LBL_4nTd8WqLs2Xc",
      "evalId": "EVAL_7mQx2KpR9vWb",
      "pass": "158",
      "fail": "19",
      "undecided": "4",
      "notApplicable": "0",
      "errors": "5"
    }
  ],
  "labelNamesUnavailable": false,
  "totals": [
    {
      "kind": "SESSION_LABEL_KIND_INTENT",
      "labelId": "LBL_4nTd8WqLs2Xc",
      "sessions": "186",
      "decidedSessions": "177",
      "failedSessions": "19"
    }
  ]
}

```

## Types

Types used by these endpoints.

### SessionLabelCount

The sessions with one intent or one outcome over a time range.

- **`labelId`** _(string)_: The label ID (`LBL_...`). `other` when no label matched the session. Empty when LiveKit did not label the session, for example because the label settings exclude it.

- **`name`** _(string)_: The name of the label. Empty for `other`, for an empty `labelId`, and when `labelNamesUnavailable` is `true`.

- **`rating`** _(SessionLabelRating)_: The rating of an outcome. Unspecified for an intent, and when the name is empty.

To learn more, see [SessionLabelRating](https://docs.livekit.io/reference/api/projects/session-labels.md#session-label-rating).

- **`deleted`** _(boolean)_: True when the label is deleted. A deleted label keeps its results.

- **`sessions`** _(int64)_: The number of sessions with the label.

- **`share`** _(number)_: The fraction of the sessions that LiveKit analyzed for labels in the range that have the label, the unlabeled sessions included. From `0` to `1`.

### SessionLabelEvalResult

The results of one eval in the sessions with one label over a time range. Each count is a number of sessions. The pass rate of the eval for the label is `pass / (pass + fail)`.

- **`kind`** _(SessionLabelKind)_: Whether `labelId` is an intent or an outcome.

To learn more, see [SessionLabelKind](https://docs.livekit.io/reference/api/projects/session-labels.md#session-label-kind).

- **`labelId`** _(string)_: The label ID (`LBL_...`), `other`, or empty, as in `labelId` of a `SessionLabelCount`.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`pass`** _(int64)_: The number of sessions in which the eval passed.

- **`fail`** _(int64)_: The number of sessions in which the eval failed.

- **`undecided`** _(int64)_: The number of sessions in which the judge could not decide the eval.

- **`notApplicable`** _(int64)_: The number of sessions to which the eval did not apply.

- **`errors`** _(int64)_: The number of sessions in which the eval failed with an error.

### SessionLabelFlow

The sessions with one pair of intent and outcome over a time range.

- **`intentId`** _(string)_: The intent ID (`LBL_...`), `other`, or empty, as in `labelId` of a `SessionLabelCount`.

- **`outcomeId`** _(string)_: The outcome ID (`LBL_...`), `other`, or empty, as in `labelId` of a `SessionLabelCount`.

- **`sessions`** _(int64)_: The number of sessions with the intent and the outcome.

### SessionLabelTotal

The eval outcome of the sessions with one label over a time range, over all evals. Only sessions with at least one eval result count.

- **`kind`** _(SessionLabelKind)_: Whether `labelId` is an intent or an outcome.

To learn more, see [SessionLabelKind](https://docs.livekit.io/reference/api/projects/session-labels.md#session-label-kind).

- **`labelId`** _(string)_: The label ID (`LBL_...`), `other`, or empty, as in `labelId` of a `SessionLabelCount`.

- **`sessions`** _(int64)_: The number of sessions with the label and at least one eval result.

- **`decidedSessions`** _(int64)_: The number of those sessions in which at least one eval passed or failed.

- **`failedSessions`** _(int64)_: The number of those sessions in which at least one eval failed. `failedSessions / decidedSessions` is the share of decided sessions with the label in which an eval failed.
