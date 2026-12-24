
## Evals

## Overview

An eval scores the finished sessions of your agents against a set of criteria. For how evals work, see [Agent Evals](https://docs.livekit.io/testing/evals.md). For the scores, see [Eval results](https://docs.livekit.io/reference/api/projects/eval-results.md).

To change the definition of an eval, [save a draft](#save-eval-draft), then [publish](#publish-eval-draft) it. Publishing makes the draft the live revision. [Update eval](#update-eval) changes only the name and description, and the change takes effect immediately, without a publish. To make an older revision live again, [roll back](#rollback-eval) the eval. To check a definition without saving it, [validate](#validate-eval) it.

Reading evals needs the Read role on the project. Creating and changing evals needs the Write role.

These endpoints need user data recording. When recording is off for the project, every request returns `400` with an `ObservabilityDisabled` detail. To learn more about user data recording, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md#overview).

To call these endpoints from the CLI, use the `lk agent eval` commands, for example `lk agent eval list`.

## The eval object

An eval of a project. The definition of the eval is in its revisions and its draft.

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

- **`name`** _(string)_: The name of the eval. It is unique among the evals of the project.

- **`description`** _(string)_: The description of the eval.

- **`active`** _(boolean)_: When `false`, the eval is deleted, and LiveKit does not score sessions with it.

- **`publishedRevision`** _(integer)_: The number of the live revision. 0 until the first publish.

- **`hasDraft`** _(boolean)_: True when the eval has a draft.

- **`agents`** _(Array<string>)_: The names of the agents that the live revision runs on. When empty, the eval runs on every agent of the project.

- **`usesJudge`** _(boolean)_: True when a criterion asks an LLM judge a question. From the draft when the eval has one, else from the live revision.

- **`scopeKey`** _(string)_: The `scope.key` of the definition, such as `tenant=acme`. From the draft when the eval has one, else from the live revision. Empty when unset.

- **`updatedAt`** _(timestamp)_: When the eval last changed.

- **`updatedBy`** _(string)_: The ID of the user who last changed the eval.

- **`updatedSource`** _(EvalSource)_: The tool that last changed the eval.

To learn more, see [EvalSource](#eval-source).

**The eval object**

```json
{
  "evalId": string,
  "name": string,
  "description": string,
  "active": boolean,
  "publishedRevision": integer,
  "hasDraft": boolean,
  "agents": Array<string>,
  "usesJudge": boolean,
  "scopeKey": string,
  "updatedAt": timestamp,
  "updatedBy": string,
  "updatedSource": EvalSource
}

```

## List evals

`GET /v0/projects/{projectId}/evals`

Lists the evals of a project, sorted by name, ignoring case. The list is always one page, with every eval. A project has at most 500 active evals. Each item has the live revision number and says whether the eval has a draft, but has no definition. To read a definition, use `GetEval`.

Returns a list of [Eval](#the-eval-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`agentName`** _(string)_ (optional): The agent name. Returns only the evals that the live revision runs on this agent, including the evals that run on every agent.

- **`showDeleted`** _(boolean)_ (optional): When `true`, the list includes the deleted evals.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "evalId": "EVAL_7mQx2KpR9vWb",
      "name": "Confirms the order number",
      "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
      "active": true,
      "publishedRevision": 2,
      "hasDraft": false,
      "agents": [
        "support-agent"
      ],
      "usesJudge": true,
      "scopeKey": "",
      "updatedAt": "2026-01-12T16:20:00Z",
      "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
      "updatedSource": "EVAL_SOURCE_API"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create eval

`POST /v0/projects/{projectId}/evals`

Creates an eval, with its definition as the first draft. The eval scores nothing until you publish the draft with `PublishEvalDraft`. Returns the eval and the draft, whose `draftEtag` you pass to `SaveEvalDraft`.

Errors: a definition with a wrong field returns `InvalidArgument`, with each field in the error details. A name that another eval of the project has returns `AlreadyExists`. A project with the maximum number of evals returns `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`name`** _(string)_ (optional): The name of the eval. It must be unique among the evals of the project.

- **`description`** _(string)_ (optional): The description of the eval.

- **`definition`** _(EvalDefinition)_ (optional): The first draft of the definition.

To learn more, see [EvalDefinition](#eval-definition).

**Response fields**

- **`eval`** _(Eval)_: The new eval.

To learn more, see [Eval](#the-eval-object).

- **`draft`** _(EvalDraft)_: The first draft.

To learn more, see [EvalDraft](#eval-draft).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 50,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 50
        }
      ]
    }
  }'

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "active": true,
    "publishedRevision": 0,
    "hasDraft": true,
    "agents": [],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-07T14:03:22Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  },
  "draft": {
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 50,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 50
        }
      ]
    },
    "draftEtag": "1",
    "updatedAt": "2026-01-07T14:03:22Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "baseRevision": 0
  }
}

```

## Get eval

`GET /v0/projects/{projectId}/evals/{evalId}`

Returns an eval and one version of its definition: the live revision, a revision that you name, or the draft. Without `version`, returns the live revision, or the draft when nothing is published. A deleted eval is still readable.

Errors: an unknown eval returns `NotFound`. A revision or a draft that the eval does not have also returns `NotFound`.

Returns the [Eval](#the-eval-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Query parameters**

- **`version.revision`** _(integer)_ (optional): A revision number.

- **`version.draft`** _(boolean)_ (optional): When `true`, the draft.

**Other response fields**

- **`draft`** _(EvalDraft)_: The draft. Set when the request named the draft, or when nothing is published.

At most one of `draft` and `revision` is set.

To learn more, see [EvalDraft](#eval-draft).

- **`revision`** _(EvalRevision)_: The revision.

At most one of `draft` and `revision` is set.

To learn more, see [EvalRevision](#eval-revision).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "active": true,
    "publishedRevision": 2,
    "hasDraft": false,
    "agents": [
      "support-agent"
    ],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-12T16:20:00Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  },
  "revision": {
    "revision": 2,
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    },
    "resolvedDefinition": {
      "inputs": {
        "transcript": true,
        "metrics": true,
        "tool_calls": true,
        "agent_instructions": true,
        "handoffs": true
      },
      "judge": {
        "review_level": "balanced",
        "cheap": {
          "model": "perplexity-flash/pplx-decider-flash-v1.2",
          "confidence": "probability"
        },
        "panel": {
          "members": [
            "perplexity-flash/pplx-decider-flash-v1.2",
            "microsoft-eu/decision-1",
            "omnijev/onejev-1.6-4b"
          ],
          "decide": "majority",
          "on_split": "uncertain"
        }
      },
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    },
    "evalVersion": "fe58c13c1e122cec19456ba3d3dcc3e2a0dfb31356588dd5403a782d8e26f676",
    "changesScores": true,
    "message": "Give the order number check more points",
    "publishedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "source": "EVAL_SOURCE_API",
    "publishedAt": "2026-01-12T16:20:00Z",
    "restoredFrom": 0
  }
}

```

## Update eval

`PATCH /v0/projects/{projectId}/evals/{evalId}`

Changes the name or the description of an eval. A field that you leave out does not change. A change takes effect at once, and does not need a publish.

Errors: an unknown eval returns `NotFound`. A name that another eval of the project has returns `AlreadyExists`.

Returns the [Eval](#the-eval-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Request body**

- **`name`** _(string)_ (optional): The new name. Unset leaves the name as it is.

- **`description`** _(string)_ (optional): The new description. Unset leaves the description as it is.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Checks that the agent repeats the order number back to the caller before it looks the order up."
  }'

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it looks the order up.",
    "active": true,
    "publishedRevision": 2,
    "hasDraft": false,
    "agents": [
      "support-agent"
    ],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-15T09:12:30Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  }
}

```

## Delete eval

`DELETE /v0/projects/{projectId}/evals/{evalId}`

Deletes an eval. LiveKit stops scoring sessions with it, and its past results stay. `UndeleteEval` brings it back.

Errors: an unknown eval returns `NotFound`.

Returns the [Eval](#the-eval-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "active": false,
    "publishedRevision": 2,
    "hasDraft": false,
    "agents": [
      "support-agent"
    ],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-15T09:12:30Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  }
}

```

## Validate eval

`POST /v0/projects/{projectId}/evals:validate`

Checks an eval definition, and saves nothing. Returns the definition with the judge defaults of the project applied, and each field that is wrong or missing. A definition can be published only when it has no violations. The call returns OK also when the definition has violations.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`definition`** _(EvalDefinition)_ (optional): The definition to check.

To learn more, see [EvalDefinition](#eval-definition).

**Response fields**

- **`definition`** _(EvalDefinition)_: The definition, with the judge defaults of the project applied.

To learn more, see [EvalDefinition](#eval-definition).

- **`violations`** _(Array<EvalViolation>)_: Each field of the definition that is wrong or missing. Empty when the definition can be published.

To learn more, see [EvalViolation](#eval-violation).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals:validate" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          }
        }
      ]
    }
  }'

```

**Response**

```json
{
  "definition": {
    "inputs": {
      "transcript": true,
      "metrics": true,
      "tool_calls": true,
      "agent_instructions": true,
      "handoffs": true
    },
    "judge": {
      "review_level": "balanced",
      "cheap": {
        "model": "perplexity-flash/pplx-decider-flash-v1.2",
        "confidence": "probability"
      },
      "panel": {
        "members": [
          "perplexity-flash/pplx-decider-flash-v1.2",
          "microsoft-eu/decision-1",
          "omnijev/onejev-1.6-4b"
        ],
        "decide": "majority",
        "on_split": "uncertain"
      }
    },
    "scope": {
      "agents": [
        "support-agent"
      ]
    },
    "run": {
      "when": {
        "intent": [
          "LBL_4nTd8WqLs2Xc"
        ],
        "min_user_turns": 2
      }
    },
    "pass_threshold": 0.8,
    "criteria": [
      {
        "id": "confirmed_order_number",
        "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
        "points": 60,
        "auto_fail": true
      },
      {
        "id": "looked_up_order",
        "type": "rule",
        "rule": {
          "in": [
            "lookup_order",
            {
              "var": "tool_calls"
            }
          ]
        }
      }
    ]
  },
  "violations": [
    {
      "path": "criteria[1].points",
      "message": "required"
    }
  ]
}

```

## Rollback eval

`POST /v0/projects/{projectId}/evals/{evalId}:rollback`

Makes a copy of an older revision of an eval the next revision, and makes it live. From now on, the eval scores every matching live session of the project with that definition. The older revision and the history do not change.

Errors: an unknown eval or revision returns `NotFound`. The live revision returns `FailedPrecondition`. A revision that would give one agent more than 100 criteria across its live evals, follow-ups included, returns `FailedPrecondition`, with a `criteria` field in the error details for each agent.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Request body**

- **`revision`** _(integer)_ (optional): The number of the revision to copy. It must not be the live revision.

- **`message`** _(string)_ (optional): A message for the history of the eval, such as the reason for the rollback.

**Response fields**

- **`eval`** _(Eval)_: The `eval` value.

To learn more, see [Eval](#the-eval-object).

- **`revision`** _(EvalRevision)_: The new live revision, a copy of the one that the request named.

To learn more, see [EvalRevision](#eval-revision).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}:rollback" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "revision": 1,
    "message": "Give both criteria equal points again"
  }'

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "active": true,
    "publishedRevision": 3,
    "hasDraft": false,
    "agents": [
      "support-agent"
    ],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-15T09:12:30Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  },
  "revision": {
    "revision": 3,
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 50,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 50
        }
      ]
    },
    "resolvedDefinition": {
      "inputs": {
        "transcript": true,
        "metrics": true,
        "tool_calls": true,
        "agent_instructions": true,
        "handoffs": true
      },
      "judge": {
        "review_level": "balanced",
        "cheap": {
          "model": "perplexity-flash/pplx-decider-flash-v1.2",
          "confidence": "probability"
        },
        "panel": {
          "members": [
            "perplexity-flash/pplx-decider-flash-v1.2",
            "microsoft-eu/decision-1",
            "omnijev/onejev-1.6-4b"
          ],
          "decide": "majority",
          "on_split": "uncertain"
        }
      },
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 50,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 50
        }
      ]
    },
    "evalVersion": "860cfcc525c427fcb419b55e7fdd9827337803ab20f80a8d72ab094ebd15f54e",
    "changesScores": true,
    "message": "Give both criteria equal points again",
    "publishedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "source": "EVAL_SOURCE_API",
    "publishedAt": "2026-01-15T09:12:30Z",
    "restoredFrom": 1
  }
}

```

## Undelete eval

`POST /v0/projects/{projectId}/evals/{evalId}:undelete`

Undeletes an eval. If it has a live revision, LiveKit scores sessions with it again.

Errors: an unknown eval returns `NotFound`. A name that another eval of the project has taken returns `AlreadyExists`. A project with the maximum number of evals returns `FailedPrecondition`. A live revision that would give one agent more than 100 criteria across its live evals, follow-ups included, returns `FailedPrecondition`, with a `criteria` field in the error details for each agent.

Returns the [Eval](#the-eval-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}:undelete" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "active": true,
    "publishedRevision": 2,
    "hasDraft": false,
    "agents": [
      "support-agent"
    ],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-12T16:20:00Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  }
}

```

## Save eval draft

`PUT /v0/projects/{projectId}/evals/{evalId}/draft`

Saves the draft of an eval, and replaces the draft that was there. The draft scores nothing until you publish it. Pass the `draftEtag` that you last read, so that you do not overwrite a change that someone else made. Leave it empty when the eval has no draft.

Errors: a definition with a wrong field returns `InvalidArgument`, with each field in the error details. A `draftEtag` that is not the current one returns `Aborted`: read the eval again, and repeat the change on its draft.

Returns the [EvalDraft](#eval-draft) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Request body**

- **`definition`** _(EvalDefinition)_ (optional): The new definition. It replaces the draft.

To learn more, see [EvalDefinition](#eval-definition).

- **`draftEtag`** _(string)_ (optional): The `draftEtag` of the draft that you last read. Empty when the eval has no draft.

**Request**

```shell
curl -X PUT "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/draft" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    }
  }'

```

**Response**

```json
{
  "draft": {
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    },
    "draftEtag": "3",
    "updatedAt": "2026-01-12T16:12:40Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "baseRevision": 1
  }
}

```

## Discard eval draft

`DELETE /v0/projects/{projectId}/evals/{evalId}/draft`

Discards the draft of an eval. The live revision does not change. Pass the `draftEtag` that you last read, so that you do not discard a change that someone else made.

Errors: an unknown eval, or an eval with no draft, returns `NotFound`. A `draftEtag` that is not the current one returns `Aborted`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Query parameters**

- **`draftEtag`** _(string)_ (optional): The `draftEtag` of the draft that you last read.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/draft" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Publish eval draft

`POST /v0/projects/{projectId}/evals/{evalId}/draft:publish`

Publishes the draft of an eval as its next revision, and makes that revision live. From now on, the eval scores every matching live session of the project, and each judged criterion uses LLM judge inference that LiveKit pays for. Pass the `draftEtag` that you last read.

Errors: a draft that is not complete returns `InvalidArgument`, with each field in the error details. A `draftEtag` that is not the current one returns `Aborted`. When the live revision changed after the draft was opened, returns `FailedPrecondition`: compare the two with `DiffEvalRevisions`, and set `allowStaleBase` to publish anyway. The live evals for one agent can have at most 100 criteria between them, follow-ups included. A draft that would go over returns `FailedPrecondition`, with a `criteria` field in the error details for each agent.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Request body**

- **`draftEtag`** _(string)_ (optional): The `draftEtag` of the draft that you last read.

- **`message`** _(string)_ (optional): A message for the history of the eval, such as what changed.

- **`allowStaleBase`** _(boolean)_ (optional): When `true`, publishes the draft also when the live revision changed after the draft was opened. The draft then replaces those changes.

**Response fields**

- **`eval`** _(Eval)_: The `eval` value.

To learn more, see [Eval](#the-eval-object).

- **`revision`** _(EvalRevision)_: The new live revision.

To learn more, see [EvalRevision](#eval-revision).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/draft:publish" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "draftEtag": "3",
    "message": "Give the order number check more points"
  }'

```

**Response**

```json
{
  "eval": {
    "evalId": "EVAL_7mQx2KpR9vWb",
    "name": "Confirms the order number",
    "description": "Checks that the agent repeats the order number back to the caller before it gives the status.",
    "active": true,
    "publishedRevision": 2,
    "hasDraft": false,
    "agents": [
      "support-agent"
    ],
    "usesJudge": true,
    "scopeKey": "",
    "updatedAt": "2026-01-12T16:20:00Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  },
  "revision": {
    "revision": 2,
    "definition": {
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    },
    "resolvedDefinition": {
      "inputs": {
        "transcript": true,
        "metrics": true,
        "tool_calls": true,
        "agent_instructions": true,
        "handoffs": true
      },
      "judge": {
        "review_level": "balanced",
        "cheap": {
          "model": "perplexity-flash/pplx-decider-flash-v1.2",
          "confidence": "probability"
        },
        "panel": {
          "members": [
            "perplexity-flash/pplx-decider-flash-v1.2",
            "microsoft-eu/decision-1",
            "omnijev/onejev-1.6-4b"
          ],
          "decide": "majority",
          "on_split": "uncertain"
        }
      },
      "scope": {
        "agents": [
          "support-agent"
        ]
      },
      "run": {
        "when": {
          "intent": [
            "LBL_4nTd8WqLs2Xc"
          ],
          "min_user_turns": 2
        }
      },
      "pass_threshold": 0.8,
      "criteria": [
        {
          "id": "confirmed_order_number",
          "question": "Did the agent repeat the order number back to the caller before it gave the order status?",
          "points": 60,
          "auto_fail": true
        },
        {
          "id": "looked_up_order",
          "type": "rule",
          "rule": {
            "in": [
              "lookup_order",
              {
                "var": "tool_calls"
              }
            ]
          },
          "points": 40
        }
      ]
    },
    "evalVersion": "fe58c13c1e122cec19456ba3d3dcc3e2a0dfb31356588dd5403a782d8e26f676",
    "changesScores": true,
    "message": "Give the order number check more points",
    "publishedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "source": "EVAL_SOURCE_API",
    "publishedAt": "2026-01-12T16:20:00Z",
    "restoredFrom": 0
  }
}

```

## List eval history

`GET /v0/projects/{projectId}/evals/{evalId}/history`

Lists the history of an eval, newest first: each publish, rollback, delete and undelete, and each change of its name or description.

Returns a list of [EvalHistoryEntry](#eval-history-entry) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`kinds`** _(Array<EvalHistoryKind>)_ (optional): The kinds of entries to return. When empty, returns every kind. To list only the revisions, set `EVAL_HISTORY_KIND_PUBLISHED` and `EVAL_HISTORY_KIND_ROLLED_BACK`. Use a cursor only with the same `kinds` as the request that returned it.

To learn more, see [EvalHistoryKind](#eval-history-kind).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/history" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "kind": "EVAL_HISTORY_KIND_PUBLISHED",
      "revision": 2,
      "changesScores": true,
      "message": "Give the order number check more points",
      "actorId": "LIYM4YkVTydCfM4Jm1kXpq",
      "source": "EVAL_SOURCE_API",
      "occurredAt": "2026-01-12T16:20:00Z",
      "restoredFrom": 0,
      "evalVersion": "fe58c13c1e122cec19456ba3d3dcc3e2a0dfb31356588dd5403a782d8e26f676"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Diff eval revisions

`GET /v0/projects/{projectId}/evals/{evalId}/diff`

Returns the changes between two versions of the definition of an eval, field by field. Each version is a revision or the draft. The changes are to the definition as it was written, without the judge defaults of the project.

Errors: an unknown eval, revision or draft returns `NotFound`.

Returns the full list of [EvalFieldChange](#eval-field-change) objects.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`evalId`** _(string)_: The eval ID (`EVAL_...`).

**Query parameters**

- **`from.revision`** _(integer)_ (optional): A revision number.

- **`from.draft`** _(boolean)_ (optional): When `true`, the draft.

- **`to.revision`** _(integer)_ (optional): A revision number.

- **`to.draft`** _(boolean)_ (optional): When `true`, the draft.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/evals/${EVAL_ID}/diff" \
  -G \
  --data-urlencode "from.revision=1" \
  --data-urlencode "to.revision=2" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "changes": [
    {
      "path": "criteria[confirmed_order_number].points",
      "kind": "EVAL_FIELD_CHANGE_KIND_CHANGED",
      "oldValue": 50,
      "newValue": 60
    }
  ]
}

```

## Get eval defaults

`GET /v0/projects/{projectId}/eval-defaults`

Returns the judge defaults of the project, and the judge models that a definition can name. Each eval uses the judge defaults for the judge settings that its definition does not set.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Response fields**

- **`defaults`** _(JudgeDefaults)_: The `defaults` value.

To learn more, see [JudgeDefaults](#judge-defaults).

- **`judgeModels`** _(Array<string>)_: The IDs of the judge models that a definition can name, such as in `judge.cheap.model` or `judge.panel.members`.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/eval-defaults" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "defaults": {
    "definition": {
      "judge": {
        "review_level": "balanced",
        "cheap": {
          "model": "perplexity-flash/pplx-decider-flash-v1.2",
          "confidence": "probability"
        },
        "panel": {
          "members": [
            "perplexity-flash/pplx-decider-flash-v1.2",
            "microsoft-eu/decision-1",
            "omnijev/onejev-1.6-4b"
          ],
          "decide": "majority",
          "on_split": "uncertain"
        }
      }
    },
    "updatedBy": "",
    "updatedSource": "EVAL_SOURCE_UNSPECIFIED"
  },
  "judgeModels": [
    "perplexity-flash/pplx-decider-flash-v1.2",
    "microsoft-eu/decision-1",
    "omnijev/onejev-1.6-4b"
  ]
}

```

## Update eval defaults

`PUT /v0/projects/{projectId}/eval-defaults`

Replaces the judge defaults of the project. A revision keeps the defaults that it was published with, so the change reaches an eval at its next publish.

Errors: a definition with a wrong field returns `InvalidArgument`, with each field in the error details.

Returns the [JudgeDefaults](#judge-defaults) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

- **`definition`** _(JudgeDefaultsDefinition)_ (optional): The new judge defaults. They replace the ones that are set.

To learn more, see [JudgeDefaultsDefinition](#judge-defaults-definition).

**Request**

```shell
curl -X PUT "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/eval-defaults" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "definition": {
      "judge": {
        "panel": {
          "decide": "unanimous"
        }
      }
    }
  }'

```

**Response**

```json
{
  "defaults": {
    "definition": {
      "judge": {
        "review_level": "balanced",
        "cheap": {
          "model": "perplexity-flash/pplx-decider-flash-v1.2",
          "confidence": "probability"
        },
        "panel": {
          "members": [
            "perplexity-flash/pplx-decider-flash-v1.2",
            "microsoft-eu/decision-1",
            "omnijev/onejev-1.6-4b"
          ],
          "decide": "unanimous",
          "on_split": "uncertain"
        }
      }
    },
    "updatedAt": "2026-01-15T10:05:41Z",
    "updatedBy": "LIYM4YkVTydCfM4Jm1kXpq",
    "updatedSource": "EVAL_SOURCE_API"
  }
}

```

## Types

Types used by these endpoints, alongside [the eval object](#the-eval-object).

### cheap

- **`model`** _(string)_ (optional): The `model` value.

- **`confidence`** _(string)_ (optional): The `confidence` value.

Valid values: `probability`, `agreement`.

### choice

- **`description`** _(string)_ (optional): The `description` value.

- **`credit`** _(number)_ (optional): The `credit` value.

### criterion

- **`id`** _(string)_ (optional): The `id` value.

- **`type`** _(string)_ (optional): The `type` value.

Valid values: `llm`, `rule`.

- **`question`** _(string)_ (optional): The `question` value.

- **`context`** _(string)_ (optional): The `context` value.

- **`rule`** _(rule)_ (optional): The `rule` value.

To learn more, see [rule](#rule).

- **`applies_when`** _(string)_ (optional): The `applies_when` value.

- **`answer`** _(string)_ (optional): The `answer` value.

Valid values: `boolean`, `categorical`, `numeric`.

- **`choices`** _(object)_ (optional): Categorical: a map of choice ID to {description, credit}. numeric: level descriptions, ordered low to high.

- **`pass_choices`** _(Array<string>)_ (optional): The `pass_choices` value.

- **`pass_at`** _(integer)_ (optional): Scale (answer: numeric) criteria only: the lowest passing level, 1-based. It is not the eval's lowest passing score, which is `pass_threshold`.

- **`points`** _(integer)_ (optional): The `points` value.

- **`auto_fail`** _(boolean)_ (optional): The `auto_fail` value.

- **`escalate`** _(string)_ (optional): The `escalate` value.

Valid values: `auto`, `always`, `never`.

- **`grade`** _(string)_ (optional): The `grade` value.

Valid values: `session`, `turn`.

- **`min_turn_pass_rate`** _(number)_ (optional): The `min_turn_pass_rate` value.

- **`on`** _(object)_ (optional): The `on` value.

- **`follow_ups`** _(Array<criterion>)_ (optional): The `follow_ups` value.

To learn more, see [criterion](#criterion).

### EvalDefinition

The definition of an eval: the sessions that it runs on, what the judge reads, the judge settings, and the criteria with their points. The ID, the name and the description of the eval are not part of it. No property is required, because a draft can be partial. Publishing checks that the definition is complete, and ValidateEval lists what is missing.

- **`scope`** _(scope)_ (optional): The `scope` value.

To learn more, see [scope](#scope).

- **`run`** _(run)_ (optional): The `run` value.

To learn more, see [run](#run).

- **`inputs`** _(inputs)_ (optional): The `inputs` value.

To learn more, see [inputs](#inputs).

- **`judge`** _(judge)_ (optional): The `judge` value.

To learn more, see [judge](#judge).

- **`pass_threshold`** _(number)_ (optional): The eval's lowest passing score, from 0 to 1, the share of its criteria's points that a session must earn to pass. The dashboard shows it as "Passes at" a percentage. It is not a criterion's `pass_at`, which is a Scale level.

- **`total_points`** _(integer)_ (optional): The `total_points` value.

- **`criteria`** _(Array<criterion>)_ (optional): The `criteria` value.

To learn more, see [criterion](#criterion).

### EvalDraft

The draft of an eval: the next version of its definition, which scores nothing until it is published.

- **`definition`** _(EvalDefinition)_: The definition, with only the fields that its author set.

To learn more, see [EvalDefinition](#eval-definition).

- **`draftEtag`** _(string)_: The version of the draft. It changes each time the draft changes.

- **`updatedAt`** _(timestamp)_: When the draft last changed.

- **`updatedBy`** _(string)_: The ID of the user who last changed the draft.

- **`baseRevision`** _(integer)_: The live revision when the draft was made. 0 for an eval with nothing published.

### EvalFieldChange

A field that changed between two versions of a definition.

- **`path`** _(string)_: The path of the field in the definition. A criterion is named by its `id`, such as `criteria[resolved].points`.

- **`kind`** _(EvalFieldChangeKind)_: The `kind` value.

To learn more, see [EvalFieldChangeKind](#eval-field-change-kind).

- **`oldValue`** _(any)_: The value in the older version. Unset when the field was added.

- **`newValue`** _(any)_: The value in the newer version. Unset when the field was removed.

### EvalFieldChangeKind

How a field changed between two versions of a definition.

This type has these values:

- `EVAL_FIELD_CHANGE_KIND_UNSPECIFIED`
- `EVAL_FIELD_CHANGE_KIND_ADDED`
- `EVAL_FIELD_CHANGE_KIND_REMOVED`
- `EVAL_FIELD_CHANGE_KIND_CHANGED`

### EvalHistoryEntry

An entry of the history of an eval.

- **`kind`** _(EvalHistoryKind)_: The `kind` value.

To learn more, see [EvalHistoryKind](#eval-history-kind).

- **`revision`** _(integer)_: The live revision after the change.

- **`changesScores`** _(boolean)_: True when the change made a revision that changes scores.

- **`message`** _(string)_: The message that the publisher wrote. Empty for a kind that is not a publish or a rollback.

- **`actorId`** _(string)_: The ID of the user who made the change.

- **`source`** _(EvalSource)_: The tool that made the change.

To learn more, see [EvalSource](#eval-source).

- **`occurredAt`** _(timestamp)_: When the change occurred.

- **`restoredFrom`** _(integer)_: The revision that a rollback copied. 0 for every other kind.

- **`evalVersion`** _(string)_: The `evalVersion` of the live revision after the change. Empty before the first publish.

### EvalHistoryKind

The kind of an entry of the history of an eval.

This type has these values:

- `EVAL_HISTORY_KIND_UNSPECIFIED`
- `EVAL_HISTORY_KIND_PUBLISHED`
- `EVAL_HISTORY_KIND_ROLLED_BACK`
- `EVAL_HISTORY_KIND_DELETED`
- `EVAL_HISTORY_KIND_UNDELETED`
- `EVAL_HISTORY_KIND_DETAILS_CHANGED`

### EvalRevision

A published version of the definition of an eval. A revision does not change.

- **`revision`** _(integer)_: The revision number. The first publish makes revision 1.

- **`definition`** _(EvalDefinition)_: The definition, with only the fields that its author set.

To learn more, see [EvalDefinition](#eval-definition).

- **`resolvedDefinition`** _(EvalDefinition)_: The definition with the judge defaults of the project when it was published. LiveKit scores sessions with this definition.

To learn more, see [EvalDefinition](#eval-definition).

- **`evalVersion`** _(string)_: A hash of the fields of the definition that change scores. Two revisions with the same `evalVersion` give the same scores.

- **`changesScores`** _(boolean)_: True when the revision changes scores: its `evalVersion` is not the one of the revision before it.

- **`message`** _(string)_: The message that the publisher wrote.

- **`publishedBy`** _(string)_: The ID of the user who published the revision.

- **`source`** _(EvalSource)_: The tool that published the revision.

To learn more, see [EvalSource](#eval-source).

- **`publishedAt`** _(timestamp)_: When the revision was published.

- **`restoredFrom`** _(integer)_: The revision that a rollback copied. 0 when the revision is not a rollback.

### EvalSource

The tool that made a change to an eval.

This type has these values:

- `EVAL_SOURCE_UNSPECIFIED`
- `EVAL_SOURCE_DASHBOARD`
- `EVAL_SOURCE_MCP`
- `EVAL_SOURCE_API`

### EvalViolation

A field of a definition that is wrong or missing.

- **`path`** _(string)_: The path of the field in the definition, such as `criteria[0].question`.

- **`message`** _(string)_: What is wrong with the field.

### inputs

- **`transcript`** _(boolean)_ (optional) - Default: `true`: The `transcript` value.

- **`metrics`** _(boolean)_ (optional) - Default: `true`: The `metrics` value.

- **`tool_calls`** _(boolean)_ (optional) - Default: `true`: The `tool_calls` value.

- **`agent_instructions`** _(boolean)_ (optional) - Default: `true`: The `agent_instructions` value.

- **`handoffs`** _(boolean)_ (optional) - Default: `true`: The `handoffs` value.

- **`metadata`** _(Array<string>)_ (optional): The `metadata` value.

- **`max_tokens`** _(integer)_ (optional): Truncate the oldest turns first above this many tokens. Unset means no limit.

### judge

- **`review_level`** _(review_level)_ (optional): The `review_level` value.

To learn more, see [review_level](#review-level).

- **`cheap`** _(cheap)_ (optional): The `cheap` value.

To learn more, see [cheap](#cheap).

- **`panel`** _(panel)_ (optional): The `panel` value.

To learn more, see [panel](#panel).

- **`context`** _(string)_ (optional): The `context` value.

- **`examples`** _(Array<object>)_ (optional): The `examples` value.

### JudgeDefaults

The judge defaults of a project: the judge settings that each eval uses when its definition does not set its own.

- **`definition`** _(JudgeDefaultsDefinition)_: The judge defaults. Unset fields take the LiveKit defaults.

To learn more, see [JudgeDefaultsDefinition](#judge-defaults-definition).

- **`updatedAt`** _(timestamp)_: When the judge defaults last changed. Unset when they never changed.

- **`updatedBy`** _(string)_: The ID of the user who last changed the judge defaults.

- **`updatedSource`** _(EvalSource)_: The tool that last changed the judge defaults.

To learn more, see [EvalSource](#eval-source).

### JudgeDefaultsDefinition

Shape of the project-wide judge defaults applied to every eval unless an eval's own definition overrides them.

- **`judge`** _(object)_ (optional): The `judge` value.

### panel

- **`members`** _(Array<string>)_ (optional): The `members` value.

- **`decide`** _(string)_ (optional): The `decide` value.

Valid values: `majority`, `unanimous`.

- **`on_split`** _(string)_ (optional): The `on_split` value.

Valid values: `uncertain`, `human`.

### review_level

This type has these values:

- `fast`
- `balanced`
- `thorough`

### rule

A type: rule criterion's rule: a JsonLogic expression (`jsonlogic.com`) over the session variables in `rule_var`. Only the operations listed here are allowed. `tool_called_before` is a custom operation.

- **`and`** _(Array<rule>)_ (optional): The `and` value.

To learn more, see [rule](#rule).

- **`or`** _(Array<rule>)_ (optional): The `or` value.

To learn more, see [rule](#rule).

- **`!`** _(rule)_ (optional): The `!` value.

To learn more, see [rule](#rule).

- **`in`** _(object)_ (optional): [name, {`var`: `tool_calls` | `failed_tool_calls` | `handoffs` | `tags`}]: the list holds name. Or [{`var`: `intent` | `outcome` | `outcome_rating` | `close_reason`}, [names]]: the session's value is one of names.

- **`tool_called_before`** _(Array<string>)_ (optional): [tool, `later_tool`]: tool was called, and before any call to `later_tool`.

- **`<`** _(Array<number | rule_var>)_ (optional): [a, b], or [low, x, high] for a range (JsonLogic's between). One operand is a latency or usage variable, the others numbers.

- **`<=`** _(Array<number | rule_var>)_ (optional): [a, b], or [low, x, high] for a range (JsonLogic's between). One operand is a latency or usage variable, the others numbers.

- **`>`** _(Array<number | rule_var>)_ (optional): [a, b], or [low, x, high] for a range (JsonLogic's between). One operand is a latency or usage variable, the others numbers.

- **`>=`** _(Array<number | rule_var>)_ (optional): [a, b], or [low, x, high] for a range (JsonLogic's between). One operand is a latency or usage variable, the others numbers.

### rule_var

A session variable. `tool_calls`, `failed_tool_calls`, handoffs and tags are lists of names; `failed_tool_calls` holds the tools whose output the SDK marked `is_error` (the tool raised an error), once per failed call; `usage.failed_tool_calls` is their count. intent and outcome hold the session's label ID (LBL__) or `other`, and `outcome_rating` holds good, neutral or bad; each is empty when the session has no label of that kind. `close_reason` holds why the session closed: error, `job_shutdown`, `participant_disconnected`, `user_initiated`, completed or unknown; it is unset when the SDK sent none. latency._ is in ms, rolled up per session by max or mean. usage.* are counts, except `usage.session_duration` in ms. `usage.errors` counts the session's pipeline errors, and usage.<component>_errors counts one component's.

- **`var`** _(string)_ (optional): The `var` value.

Valid values: `tool_calls`, `failed_tool_calls`, `handoffs`, `tags`, `intent`, `outcome`, `outcome_rating`, `close_reason`, `latency.e2e_latency.max`, `latency.e2e_latency.mean`, `latency.stt_delay.max`, `latency.stt_delay.mean`, `latency.eot_delay.max`, `latency.eot_delay.mean`, `latency.llm_ttft.max`, `latency.llm_ttft.mean`, `latency.tts_ttfb.max`, `latency.tts_ttfb.mean`, `latency.tool_call_duration.max`, `latency.tool_call_duration.mean`, `usage.turns`, `usage.interruptions`, `usage.failed_tool_calls`, `usage.errors`, `usage.llm_errors`, `usage.stt_errors`, `usage.tts_errors`, `usage.realtime_errors`, `usage.interruption_errors`, `usage.input_tokens`, `usage.output_tokens`, `usage.cached_tokens`, `usage.tts_characters`, `usage.session_duration`.

### run

- **`when`** _(run_when)_ (optional): The `when` value.

To learn more, see [run_when](#run-when).

- **`sample_rate`** _(number)_ (optional): The `sample_rate` value.

- **`always_score`** _(object)_ (optional): The `always_score` value.

### run_when

- **`tags_any`** _(Array<string>)_ (optional): The `tags_any` value.

- **`tags_none`** _(Array<string>)_ (optional): The `tags_none` value.

- **`intent`** _(Array<string>)_ (optional): Intent label IDs (`LBL_…`) of the project, or `other` for unfamiliar sessions. The eval runs only on sessions labeled with one of them.

- **`outcome`** _(Array<string>)_ (optional): Outcome label IDs (`LBL_…`) of the project, or `other` for unfamiliar sessions. The eval runs only on sessions labeled with one of them.

- **`intent_none`** _(Array<string>)_ (optional): Intent label IDs (`LBL_…`), or `other`. The eval skips sessions labeled with any of them.

- **`outcome_none`** _(Array<string>)_ (optional): Outcome label IDs (`LBL_…`), or `other`. The eval skips sessions labeled with any of them.

- **`unlabeled`** _(string)_ (optional): What to do with a session that has no label of a kind this eval filters on, for example because labeling failed. `skip` (the default) does not run the eval on it; `include` runs it.

Valid values: `skip`, `include`.

- **`min_duration`** _(string)_ (optional): The `min_duration` value.

- **`max_duration`** _(string)_ (optional): The `max_duration` value.

- **`min_user_turns`** _(integer)_ (optional): The `min_user_turns` value.

- **`metadata`** _(Map<string, string>)_ (optional): The `metadata` value.

### scope

- **`projects`** _(Array<string>)_ (optional): The `projects` value.

- **`agents`** _(Array<string>)_ (optional): The `agents` value.

- **`key`** _(string)_ (optional): The `key` value.
