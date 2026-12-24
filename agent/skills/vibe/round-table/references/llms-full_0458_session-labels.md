
## Session labels

## Overview

Session labels classify the finished sessions of your agents by intent, which is what the user wanted, and outcome, which is how the session ended. An LLM reads the description of each label and assigns one intent and one outcome to each agent job in a session. For how labels work, see [Labels](https://docs.livekit.io/testing/evals/labels.md). To count the sessions with each label, see [Session label results](https://docs.livekit.io/reference/api/projects/session-label-results.md).

The [session label settings](#get-session-label-settings) select the sessions that LiveKit labels.

Reading labels and settings needs the Read role on the project. Creating and changing them needs the Write role.

These endpoints need user data recording. When recording is off for the project, every request returns `400` with an `ObservabilityDisabled` detail. To learn more about user data recording, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#overview).

To call these endpoints from the CLI, use the `lk agent eval label` commands, for example `lk agent eval label list`.

## The session label object

An intent or an outcome that an LLM assigns to each finished session.

- **`labelId`** _(string)_: The label ID (`LBL_...`).

- **`kind`** _(SessionLabelKind)_: The `kind` value.

To learn more, see [SessionLabelKind](#session-label-kind).

- **`name`** _(string)_: The name of the label. It is unique among the active labels of the same kind. Evals and results refer to the label by `labelId`, so a new name does not change them.

- **`description`** _(string)_: What the label means. The LLM that assigns labels reads it.

- **`agents`** _(Array<string>)_: The names of the agents that the label applies to. When empty, the label applies to every agent of the project.

- **`active`** _(boolean)_: When `false`, the label is deleted, and LiveKit does not assign it.

- **`createdAt`** _(timestamp)_: When the label was created.

- **`updatedAt`** _(timestamp)_: When the label last changed.

- **`updatedBy`** _(string)_: The ID of the user who last changed the label.

- **`updatedSource`** _(EvalSource)_: The tool that last changed the label.

To learn more, see [EvalSource](https://docs.livekit.io/reference/api/projects/evals.md#eval-source).

- **`rating`** _(SessionLabelRating)_: The rating of an outcome. Unspecified for an intent.

To learn more, see [SessionLabelRating](#session-label-rating).

**The session label object**

```json
{
  "labelId": string,
  "kind": SessionLabelKind,
  "name": string,
  "description": string,
  "agents": Array<string>,
  "active": boolean,
  "createdAt": timestamp,
  "updatedAt": timestamp,
  "updatedBy": string,
  "updatedSource": EvalSource,
  "rating": SessionLabelRating
}

```

## List session labels

`GET /v0/projects/{projectId}/session-labels`

Lists the session labels of a project, sorted by name, ignoring case. The list is always one page, with every label of the kind. A project has at most 500 active labels of each kind.

Returns a list of [SessionLabel](#the-session-label-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`kind`** _(SessionLabelKind)_ (optional): The kind of labels to return. When unset, returns both kinds.

To learn more, see [SessionLabelKind](#session-label-kind).

- **`showDeleted`** _(boolean)_ (optional): When `true`, the list includes the deleted labels.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "labelId": "LBL_9hRk3VmPz6Jy",
      "kind": "SESSION_LABEL_KIND_OUTCOME",
      "name": "Resolved",
      "description": "The agent answered the question or finished the task, and the caller did not ask for a person.",
      "agents": [
        "support-agent"
      ],
      "active": true,
      "createdAt": "2026-01-06T15:02:11Z",
      "updatedAt": "2026-01-06T15:02:11Z",
      "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
      "updatedSource": "EVAL_SOURCE_API",
      "rating": "SESSION_LABEL_RATING_GOOD"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create session label

`POST /v0/projects/{projectId}/session-labels`

Creates a session label. LiveKit applies the label to the sessions that end after the label exists, and the label does not reach sessions that ended before. The LLM that assigns labels reads the `description` of each label, so a description is required. The first label of a project turns labeling on, and each labeled session uses LLM inference that LiveKit pays for.

Errors: a field that is wrong returns `InvalidArgument`, with each field in the error details. A name that another active label of the same kind has returns `AlreadyExists`. A project with the maximum number of active labels of the kind, or an agent that would have too many labels of the kind, returns `FailedPrecondition`.

Returns the [SessionLabel](#the-session-label-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`kind`** _(SessionLabelKind)_ (optional): The kind of the label. Required. It does not change later.

To learn more, see [SessionLabelKind](#session-label-kind).

- **`name`** _(string)_ (optional): The name of the label, 1 to 64 characters. It must be unique among the active labels of the same kind. `other` and `none_of_these` are reserved.

- **`description`** _(string)_ (optional): What the label means, 1 to 500 characters. The LLM that assigns labels reads it, so say which sessions get the label. Required.

- **`agents`** _(Array<string>)_ (optional): The names of the agents that the label applies to. When empty, the label applies to every agent of the project.

- **`rating`** _(SessionLabelRating)_ (optional): For an outcome only: whether it is a good, neutral or bad way for a session to end. Defaults to `SESSION_LABEL_RATING_NEUTRAL`. Leave it unset for an intent.

To learn more, see [SessionLabelRating](#session-label-rating).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "SESSION_LABEL_KIND_OUTCOME",
    "name": "Resolved",
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person.",
    "agents": [
      "support-agent"
    ],
    "rating": "SESSION_LABEL_RATING_GOOD"
  }'

```

**Response**

```json
{
  "label": {
    "labelId": "LBL_9hRk3VmPz6Jy",
    "kind": "SESSION_LABEL_KIND_OUTCOME",
    "name": "Resolved",
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person.",
    "agents": [
      "support-agent"
    ],
    "active": true,
    "createdAt": "2026-01-06T15:02:11Z",
    "updatedAt": "2026-01-06T15:02:11Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API",
    "rating": "SESSION_LABEL_RATING_GOOD"
  }
}

```

## Update session label

`PATCH /v0/projects/{projectId}/session-labels/{labelId}`

Changes a session label. A field that you leave out does not change. The kind of a label does not change. A change applies to the sessions that end after it. Evals refer to a label by its ID, so a new name does not change them.

Errors: an unknown label returns `NotFound`. A deleted label returns `FailedPrecondition`. A field that is wrong returns `InvalidArgument`. A name that another active label of the same kind has returns `AlreadyExists`.

Returns the [SessionLabel](#the-session-label-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`labelId`** _(string)_: The label ID (`LBL_...`).

**Request body**

- **`name`** _(string)_ (optional): The new name. Unset leaves the name as it is.

- **`description`** _(string)_ (optional): The new description. Unset leaves the description as it is.

- **`agents`** _(SessionLabelAgents)_ (optional): The new agents. Unset leaves the agents as they are. A value with no names makes the label apply to every agent.

To learn more, see [SessionLabelAgents](#session-label-agents).

- **`rating`** _(SessionLabelRating)_ (optional): The new rating, for an outcome only. Unset leaves the rating as it is.

To learn more, see [SessionLabelRating](#session-label-rating).

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels/${LABEL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person or call back."
  }'

```

**Response**

```json
{
  "label": {
    "labelId": "LBL_9hRk3VmPz6Jy",
    "kind": "SESSION_LABEL_KIND_OUTCOME",
    "name": "Resolved",
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person or call back.",
    "agents": [
      "support-agent"
    ],
    "active": true,
    "createdAt": "2026-01-06T15:02:11Z",
    "updatedAt": "2026-01-15T09:12:30Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API",
    "rating": "SESSION_LABEL_RATING_GOOD"
  }
}

```

## Delete session label

`DELETE /v0/projects/{projectId}/session-labels/{labelId}`

Deletes a session label. LiveKit stops assigning it, and the labels that it assigned to past sessions stay. The response lists the active evals that still name the label in `run.when`. The delete happens either way, so fix those evals. `UndeleteSessionLabel` brings the label back with the same ID. Deleting a deleted label changes nothing.

Errors: an unknown label returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`labelId`** _(string)_: The label ID (`LBL_...`).

**Response fields**

- **`label`** _(SessionLabel)_: The deleted label.

To learn more, see [SessionLabel](#the-session-label-object).

- **`referencingEvals`** _(Array<Eval>)_: The active evals that still name the label in `run.when`, in the live revision or in the draft. Each one has no definition: read it with `GetEval`.

To learn more, see [Eval](https://docs.livekit.io/reference/api/projects/evals.md#the-eval-object).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels/${LABEL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "label": {
    "labelId": "LBL_9hRk3VmPz6Jy",
    "kind": "SESSION_LABEL_KIND_OUTCOME",
    "name": "Resolved",
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person.",
    "agents": [
      "support-agent"
    ],
    "active": false,
    "createdAt": "2026-01-06T15:02:11Z",
    "updatedAt": "2026-01-06T15:02:11Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API",
    "rating": "SESSION_LABEL_RATING_GOOD"
  },
  "referencingEvals": []
}

```

## Undelete session label

`POST /v0/projects/{projectId}/session-labels/{labelId}:undelete`

Undeletes a session label, with its old ID, so the evals that name the ID match it again. The name and the limits of the project apply again. Undeleting an active label changes nothing.

Errors: an unknown label returns `NotFound`. A name that another active label of the same kind has taken returns `AlreadyExists`. A project with the maximum number of active labels of the kind, or an agent that would have too many labels of the kind, returns `FailedPrecondition`.

Returns the [SessionLabel](#the-session-label-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`labelId`** _(string)_: The label ID (`LBL_...`).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-labels/${LABEL_ID}:undelete" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "label": {
    "labelId": "LBL_9hRk3VmPz6Jy",
    "kind": "SESSION_LABEL_KIND_OUTCOME",
    "name": "Resolved",
    "description": "The agent answered the question or finished the task, and the caller did not ask for a person.",
    "agents": [
      "support-agent"
    ],
    "active": true,
    "createdAt": "2026-01-06T15:02:11Z",
    "updatedAt": "2026-01-06T15:02:11Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API",
    "rating": "SESSION_LABEL_RATING_GOOD"
  }
}

```

## Get session label settings

`GET /v0/projects/{projectId}/session-label-settings`

Returns the settings that decide which sessions LiveKit labels. A project that never changed them has the default values.

Returns the [SessionLabelSettings](#session-label-settings) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-label-settings" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "settings": {
    "confidenceThreshold": 0.7,
    "minDuration": "30s",
    "minUserTurns": 1,
    "tagsNone": [
      "test-call"
    ],
    "updatedAt": "2026-01-06T14:55:47Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  }
}

```

## Update session label settings

`PUT /v0/projects/{projectId}/session-label-settings`

Replaces the session label settings of a project. A field that you leave out goes back to its default value, so send every field that you want to keep.

Errors: a value that is wrong, such as a `confidenceThreshold` outside the range, returns `InvalidArgument`, with each field in the error details.

Returns the [SessionLabelSettings](#session-label-settings) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`settings`** _(SessionLabelSettings)_ (optional): The new settings. They replace the ones that are set, and a field that you leave out goes back to its default. The API ignores `updatedAt`, `updatedBy` and `updatedSource`.

To learn more, see [SessionLabelSettings](#session-label-settings).

**Request**

```shell
curl -X PUT "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/session-label-settings" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "settings": {
      "minDuration": "30s",
      "tagsNone": [
        "test-call"
      ]
    }
  }'

```

**Response**

```json
{
  "settings": {
    "confidenceThreshold": 0.7,
    "minDuration": "30s",
    "minUserTurns": 1,
    "tagsNone": [
      "test-call"
    ],
    "updatedAt": "2026-01-06T14:55:47Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  }
}

```

## Types

Types used by these endpoints, alongside [the session label object](#the-session-label-object).

### SessionLabelAgents

A list of agent names. It tells an empty list, which means every agent, from a field that is not set.

- **`names`** _(Array<string>)_ (optional): The agent names. When empty, every agent of the project.

### SessionLabelKind

Whether a session label is an intent or an outcome.

This type has these values:

- `SESSION_LABEL_KIND_UNSPECIFIED`
- `SESSION_LABEL_KIND_INTENT`
- `SESSION_LABEL_KIND_OUTCOME`

### SessionLabelRating

Whether an outcome is a good or bad way for a session to end. LiveKit flags an agent when a bad outcome rises or a good one falls. A neutral outcome never flags an agent. An intent has no rating.

This type has these values:

- `SESSION_LABEL_RATING_UNSPECIFIED`
- `SESSION_LABEL_RATING_GOOD`
- `SESSION_LABEL_RATING_NEUTRAL`
- `SESSION_LABEL_RATING_BAD`

### SessionLabelSettings

The settings that decide which sessions LiveKit labels.

- **`confidenceThreshold`** _(number)_ (optional): The lowest confidence at which the LLM keeps a label for a session. From above 0 to 1. Defaults to 0.7.

- **`minDuration`** _(string)_ (optional): The shortest session to label, as a whole number with a unit of `s`, `m` or `h`, such as `30s`. Unset means no limit.

- **`minUserTurns`** _(integer)_ (optional): The fewest user turns that a session needs to be labeled. Defaults to 1.

- **`tagsNone`** _(Array<string>)_ (optional): LiveKit does not label a session that has any of these tags.

- **`updatedAt`** _(timestamp)_ (optional): When the settings last changed. Unset when they never changed. Ignored in a request.

- **`updatedBy`** _(string)_ (optional): The ID of the user who last changed the settings. Ignored in a request.

- **`updatedSource`** _(EvalSource)_ (optional): The tool that last changed the settings. Ignored in a request.

To learn more, see [EvalSource](https://docs.livekit.io/reference/api/projects/evals.md#eval-source).
