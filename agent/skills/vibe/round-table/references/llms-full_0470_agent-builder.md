
## Agent Builder

## Overview

An Agent Builder agent is a voice agent that LiveKit builds from a configuration instead of from code that you write. For how Agent Builder works, see [Agent Builder](https://docs.livekit.io/agents/start/builder.md).

[Create](#create-agent) and [update](#update-agent) save a configuration as a new version. An update replaces the whole configuration, and properties that you leave out return to their defaults. The running agent doesn't change until you [deploy](#deploy-agent) it. The deploy returns before the build finishes. To check the result, [get the agent](#get-agent) until `deployment.status` is `DEPLOYMENT_STATUS_RUNNING` or `DEPLOYMENT_STATUS_BUILD_FAILED`.

Each Agent Builder agent also runs as a LiveKit Cloud agent. To list its secrets, call [List agent secrets](https://docs.livekit.io/reference/api/projects/agents/secrets.md#list-agent-secrets) with the `cloudAgentId` value.

Listing and getting agents and their versions needs the Read role on the project. Creating, updating, and deploying agents, and getting the code URL, need the Write role. Deleting an agent and updating its secrets need the Admin role.

To call these endpoints from the CLI, use the `lk agent builder` commands, for example `lk agent builder list`.

## The agent object

An agent made from a configuration.

- **`id`** _(string)_: The ID of the Agent Builder agent (`AB_...`), as the dashboard shows it.

- **`projectId`** _(string)_: The `projectId` value.

- **`name`** _(string)_: The name the agent registers under. Dispatch this name to send the agent to a room.

- **`cloudAgentId`** _(string)_: The ID of the agent on LiveKit Cloud (`CA_...`), as other agent APIs and the `lk` CLI show it.

- **`versionId`** _(string)_: The version that holds the current configuration.

- **`config`** _(AgentConfig)_: The current configuration. `ListAgents` does not set it.

To learn more, see [AgentConfig](#agent-config).

- **`deployment`** _(Deployment)_: The deployment of the agent. Unset when the API cannot read the status.

To learn more, see [Deployment](#deployment).

- **`createdAt`** _(timestamp)_: The `createdAt` value.

- **`updatedAt`** _(timestamp)_: The `updatedAt` value.

**The agent object**

```json
{
  "id": string,
  "projectId": string,
  "name": string,
  "cloudAgentId": string,
  "versionId": string,
  "config": AgentConfig,
  "deployment": Deployment,
  "createdAt": timestamp,
  "updatedAt": timestamp
}

```

## List agents

`GET /v0/projects/{projectId}/agent-builder/agents`

Lists the Agent Builder agents of a project by name, with the deployment status of each. The list does not include configurations. To get the configuration of an agent, call `GetAgent`.

Returns a list of [agentbuilder.Agent](#the-agentbuilder-agent-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "ab_6wq2nfk8t3r",
      "projectId": "p_f9779j5lpvh",
      "name": "order-status",
      "cloudAgentId": "CA_Tf8wLq3NzX5d",
      "versionId": "abv_m4x9pc2hz7k",
      "deployment": {
        "status": "DEPLOYMENT_STATUS_RUNNING",
        "versionId": "",
        "deployedAt": "2026-01-13T10:32:58Z"
      },
      "createdAt": "2026-01-12T15:04:22Z",
      "updatedAt": "2026-01-13T10:31:47Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create agent

`POST /v0/projects/{projectId}/agent-builder/agents`

Creates an Agent Builder agent from a name and a configuration. The agent is not deployed: call `DeployAgent` to run it. Unset configuration properties take their default, and unknown properties are ignored. A configuration that is not valid fails with `InvalidArgument` and a `google.rpc.BadRequest` detail. It has a field violation for each problem, up to 100, which names a field, such as `config.httpTools[0].url`, and what is wrong with it. A config with more problems gets one last violation for `config` that says how many more. `********` is not a valid header value: send the value itself.

Returns the [agentbuilder.Agent](#the-agentbuilder-agent-object) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`name`** _(string)_ (optional): The agent name. The agent registers under this name, and you use it to dispatch the agent to a room. It starts with a letter, and has only letters, digits, `_`, and `-`. At most 128 characters. Must be unique in the project.

- **`config`** _(AgentConfig)_ (optional): The configuration. Unset uses the default configuration.

To learn more, see [AgentConfig](#agent-config).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "order-status",
    "config": {
      "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
      "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
      "metadata": {
        "customer_name": {
          "type": "string",
          "name": "customer_name",
          "default": "there"
        }
      },
      "httpTools": [
        {
          "name": "get_order",
          "description": "Look up an order by its number.",
          "method": "GET",
          "url": "https://api.example.com/orders/:order_id",
          "parameters": [
            {
              "name": "order_id",
              "description": "The order number."
            }
          ],
          "headers": [
            {
              "name": "Authorization",
              "value": "Bearer {{secrets.ORDERS_API_KEY}}"
            }
          ]
        }
      ],
      "endCallTool": {
        "enabled": true,
        "description": "The caller has no more questions.",
        "instructions": "Thank the caller and say goodbye."
      }
    }
  }'

```

**Response**

```json
{
  "agent": {
    "id": "ab_6wq2nfk8t3r",
    "projectId": "p_f9779j5lpvh",
    "name": "order-status",
    "cloudAgentId": "CA_Tf8wLq3NzX5d",
    "versionId": "abv_2rj7tqe5w8n",
    "config": {
      "builderAgentMode": "prompt_instructions",
      "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
      "greetUser": true,
      "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
      "allowGreetingInterrupt": true,
      "metadata": {
        "customer_name": {
          "type": "string",
          "name": "customer_name",
          "default": "there"
        }
      },
      "modelMode": "pipeline",
      "stt": "deepgram/nova-3",
      "sttLanguage": "en",
      "keytermDetection": true,
      "keyterms": "",
      "llm": "google/gemma-4-31b-it",
      "llmReasoningEffort": "none",
      "tts": "cartesia/sonic-3",
      "ttsLanguage": "en",
      "ttsVoiceType": "default",
      "ttsVoice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
      "expressive": true,
      "noiseCancellation": "quail-vf-s",
      "backgroundAudio": "none",
      "httpTools": [
        {
          "name": "get_order",
          "description": "Look up an order by its number.",
          "method": "GET",
          "url": "https://api.example.com/orders/:order_id",
          "parameters": [
            {
              "name": "order_id",
              "description": "The order number.",
              "type": "string",
              "required": true
            }
          ],
          "headers": [
            {
              "name": "Authorization",
              "value": "Bearer {{secrets.ORDERS_API_KEY}}"
            }
          ],
          "silent": false
        }
      ],
      "clientTools": [],
      "mcpServers": [],
      "endCallTool": {
        "enabled": true,
        "description": "The caller has no more questions.",
        "instructions": "Thank the caller and say goodbye.",
        "deleteRoom": false
      },
      "endOfCall": {
        "enabled": false,
        "url": "",
        "headers": [],
        "llm": "openai/gpt-5.2-chat-latest",
        "reasoningEffort": "low",
        "summaryInstructions": ""
      },
      "dataCollectionFields": []
    },
    "deployment": {
      "status": "DEPLOYMENT_STATUS_NOT_DEPLOYED",
      "versionId": ""
    },
    "createdAt": "2026-01-12T15:04:22Z",
    "updatedAt": "2026-01-12T15:04:22Z"
  }
}

```

## Get agent

`GET /v0/projects/{projectId}/agent-builder/agents/{agentId}`

Returns an Agent Builder agent with its current configuration and its deployment status. A `READ` member reads `********` in place of each header value.

Returns the [agentbuilder.Agent](#the-agentbuilder-agent-object) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "agent": {
    "id": "ab_6wq2nfk8t3r",
    "projectId": "p_f9779j5lpvh",
    "name": "order-status",
    "cloudAgentId": "CA_Tf8wLq3NzX5d",
    "versionId": "abv_m4x9pc2hz7k",
    "config": {
      "builderAgentMode": "prompt_instructions",
      "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
      "greetUser": true,
      "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
      "allowGreetingInterrupt": true,
      "metadata": {
        "customer_name": {
          "type": "string",
          "name": "customer_name",
          "default": "there"
        }
      },
      "modelMode": "pipeline",
      "stt": "deepgram/nova-3",
      "sttLanguage": "en",
      "keytermDetection": true,
      "keyterms": "Acme, Acme Express",
      "llm": "google/gemma-4-31b-it",
      "llmReasoningEffort": "none",
      "tts": "cartesia/sonic-3",
      "ttsLanguage": "en",
      "ttsVoiceType": "default",
      "ttsVoice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
      "expressive": true,
      "noiseCancellation": "quail-vf-s",
      "backgroundAudio": "none",
      "httpTools": [
        {
          "name": "get_order",
          "description": "Look up an order by its number.",
          "method": "GET",
          "url": "https://api.example.com/orders/:order_id",
          "parameters": [
            {
              "name": "order_id",
              "description": "The order number.",
              "type": "string",
              "required": true
            }
          ],
          "headers": [
            {
              "name": "Authorization",
              "value": "Bearer {{secrets.ORDERS_API_KEY}}"
            }
          ],
          "silent": false
        }
      ],
      "clientTools": [],
      "mcpServers": [],
      "endCallTool": {
        "enabled": true,
        "description": "The caller has no more questions.",
        "instructions": "Thank the caller and say goodbye.",
        "deleteRoom": false
      },
      "endOfCall": {
        "enabled": false,
        "url": "",
        "headers": [],
        "llm": "openai/gpt-5.2-chat-latest",
        "reasoningEffort": "low",
        "summaryInstructions": ""
      },
      "dataCollectionFields": []
    },
    "deployment": {
      "status": "DEPLOYMENT_STATUS_RUNNING",
      "versionId": "abv_m4x9pc2hz7k",
      "deployedAt": "2026-01-13T10:32:58Z"
    },
    "createdAt": "2026-01-12T15:04:22Z",
    "updatedAt": "2026-01-13T10:31:47Z"
  }
}

```

## Update agent

`PATCH /v0/projects/{projectId}/agent-builder/agents/{agentId}`

Changes the configuration of an Agent Builder agent, its name, or both. A new configuration makes a new version. A new name does not. The running agent does not change until you deploy again. Until then, it keeps the old configuration and registers under the old name. After that deploy, a dispatch or a SIP dispatch rule that uses the old name no longer reaches it. A request with neither `config` nor `name` fails with `InvalidArgument`. A name that another Agent Builder agent of the project has fails with `AlreadyExists`. A configuration that is not valid fails as it does in `CreateAgent`, which includes `********` as a header value.

Returns the [agentbuilder.Agent](#the-agentbuilder-agent-object) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Request body**

- **`config`** _(AgentConfig)_ (optional): The new configuration. It replaces the current one: unset properties take their default, not their current value. When unset, the configuration does not change.

To learn more, see [AgentConfig](#agent-config).

- **`name`** _(string)_ (optional): The new agent name. It has the same rules as the name in `CreateAgent`. When unset, the name does not change.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
      "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
      "metadata": {
        "customer_name": {
          "type": "string",
          "name": "customer_name",
          "default": "there"
        }
      },
      "httpTools": [
        {
          "name": "get_order",
          "description": "Look up an order by its number.",
          "method": "GET",
          "url": "https://api.example.com/orders/:order_id",
          "parameters": [
            {
              "name": "order_id",
              "description": "The order number."
            }
          ],
          "headers": [
            {
              "name": "Authorization",
              "value": "Bearer {{secrets.ORDERS_API_KEY}}"
            }
          ]
        }
      ],
      "endCallTool": {
        "enabled": true,
        "description": "The caller has no more questions.",
        "instructions": "Thank the caller and say goodbye."
      },
      "keyterms": "Acme, Acme Express"
    }
  }'

```

**Response**

```json
{
  "agent": {
    "id": "ab_6wq2nfk8t3r",
    "projectId": "p_f9779j5lpvh",
    "name": "order-status",
    "cloudAgentId": "CA_Tf8wLq3NzX5d",
    "versionId": "abv_m4x9pc2hz7k",
    "config": {
      "builderAgentMode": "prompt_instructions",
      "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
      "greetUser": true,
      "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
      "allowGreetingInterrupt": true,
      "metadata": {
        "customer_name": {
          "type": "string",
          "name": "customer_name",
          "default": "there"
        }
      },
      "modelMode": "pipeline",
      "stt": "deepgram/nova-3",
      "sttLanguage": "en",
      "keytermDetection": true,
      "keyterms": "Acme, Acme Express",
      "llm": "google/gemma-4-31b-it",
      "llmReasoningEffort": "none",
      "tts": "cartesia/sonic-3",
      "ttsLanguage": "en",
      "ttsVoiceType": "default",
      "ttsVoice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
      "expressive": true,
      "noiseCancellation": "quail-vf-s",
      "backgroundAudio": "none",
      "httpTools": [
        {
          "name": "get_order",
          "description": "Look up an order by its number.",
          "method": "GET",
          "url": "https://api.example.com/orders/:order_id",
          "parameters": [
            {
              "name": "order_id",
              "description": "The order number.",
              "type": "string",
              "required": true
            }
          ],
          "headers": [
            {
              "name": "Authorization",
              "value": "Bearer {{secrets.ORDERS_API_KEY}}"
            }
          ],
          "silent": false
        }
      ],
      "clientTools": [],
      "mcpServers": [],
      "endCallTool": {
        "enabled": true,
        "description": "The caller has no more questions.",
        "instructions": "Thank the caller and say goodbye.",
        "deleteRoom": false
      },
      "endOfCall": {
        "enabled": false,
        "url": "",
        "headers": [],
        "llm": "openai/gpt-5.2-chat-latest",
        "reasoningEffort": "low",
        "summaryInstructions": ""
      },
      "dataCollectionFields": []
    },
    "deployment": {
      "status": "DEPLOYMENT_STATUS_RUNNING",
      "versionId": "abv_2rj7tqe5w8n",
      "deployedAt": "2026-01-12T15:05:31Z"
    },
    "createdAt": "2026-01-12T15:04:22Z",
    "updatedAt": "2026-01-13T10:31:47Z"
  }
}

```

## Delete agent

`DELETE /v0/projects/{projectId}/agent-builder/agents/{agentId}`

Deletes an Agent Builder agent, its versions, and its deployment.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Deploy agent

`POST /v0/projects/{projectId}/agent-builder/agents/{agentId}:deploy`

Starts a deployment of the current configuration of an Agent Builder agent, or of an earlier version. The call returns when the build starts, with the status `DEPLOYMENT_STATUS_BUILDING`. The build continues after the call returns. Call `GetAgent` to follow the deployment until its status is `DEPLOYMENT_STATUS_RUNNING` or `DEPLOYMENT_STATUS_BUILD_FAILED`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Request body**

- **`versionId`** _(string)_ (optional): The version to deploy. Empty deploys the current configuration.

**Response fields**

- **`versionId`** _(string)_: The version that the deployment builds.

- **`status`** _(DeploymentStatus)_: The deployment status, which is `DEPLOYMENT_STATUS_BUILDING`. Call `GetAgent` to follow the deployment.

To learn more, see [DeploymentStatus](#deployment-status).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}:deploy" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'

```

**Response**

```json
{
  "versionId": "abv_m4x9pc2hz7k",
  "status": "DEPLOYMENT_STATUS_BUILDING"
}

```

## List agent versions

`GET /v0/projects/{projectId}/agent-builder/agents/{agentId}/versions`

Lists the versions of an Agent Builder agent, newest first, each with its configuration. To deploy an earlier version, pass its ID to `DeployAgent`. To make its configuration current again, pass the configuration to `UpdateAgent`. A `READ` member reads `********` in place of each header value.

Returns a list of [AgentVersion](#agent-version) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}/versions" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "abv_m4x9pc2hz7k",
      "config": {
        "builderAgentMode": "prompt_instructions",
        "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
        "greetUser": true,
        "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
        "allowGreetingInterrupt": true,
        "metadata": {
          "customer_name": {
            "type": "string",
            "name": "customer_name",
            "default": "there"
          }
        },
        "modelMode": "pipeline",
        "stt": "deepgram/nova-3",
        "sttLanguage": "en",
        "keytermDetection": true,
        "keyterms": "Acme, Acme Express",
        "llm": "google/gemma-4-31b-it",
        "llmReasoningEffort": "none",
        "tts": "cartesia/sonic-3",
        "ttsLanguage": "en",
        "ttsVoiceType": "default",
        "ttsVoice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        "expressive": true,
        "noiseCancellation": "quail-vf-s",
        "backgroundAudio": "none",
        "httpTools": [
          {
            "name": "get_order",
            "description": "Look up an order by its number.",
            "method": "GET",
            "url": "https://api.example.com/orders/:order_id",
            "parameters": [
              {
                "name": "order_id",
                "description": "The order number.",
                "type": "string",
                "required": true
              }
            ],
            "headers": [
              {
                "name": "Authorization",
                "value": "Bearer {{secrets.ORDERS_API_KEY}}"
              }
            ],
            "silent": false
          }
        ],
        "clientTools": [],
        "mcpServers": [],
        "endCallTool": {
          "enabled": true,
          "description": "The caller has no more questions.",
          "instructions": "Thank the caller and say goodbye.",
          "deleteRoom": false
        },
        "endOfCall": {
          "enabled": false,
          "url": "",
          "headers": [],
          "llm": "openai/gpt-5.2-chat-latest",
          "reasoningEffort": "low",
          "summaryInstructions": ""
        },
        "dataCollectionFields": []
      },
      "ownerId": "LIYM4YkVTydCfM4Jm1kXpq",
      "createdAt": "2026-01-13T10:31:47Z",
      "deployedAt": "2026-01-13T10:32:58Z"
    },
    {
      "id": "abv_2rj7tqe5w8n",
      "config": {
        "builderAgentMode": "prompt_instructions",
        "instructions": "You help callers check the status of their orders. Ask for the order number, then look it up.",
        "greetUser": true,
        "greetingInstructions": "Greet {{metadata.customer_name}} and ask for their order number.",
        "allowGreetingInterrupt": true,
        "metadata": {
          "customer_name": {
            "type": "string",
            "name": "customer_name",
            "default": "there"
          }
        },
        "modelMode": "pipeline",
        "stt": "deepgram/nova-3",
        "sttLanguage": "en",
        "keytermDetection": true,
        "keyterms": "",
        "llm": "google/gemma-4-31b-it",
        "llmReasoningEffort": "none",
        "tts": "cartesia/sonic-3",
        "ttsLanguage": "en",
        "ttsVoiceType": "default",
        "ttsVoice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        "expressive": true,
        "noiseCancellation": "quail-vf-s",
        "backgroundAudio": "none",
        "httpTools": [
          {
            "name": "get_order",
            "description": "Look up an order by its number.",
            "method": "GET",
            "url": "https://api.example.com/orders/:order_id",
            "parameters": [
              {
                "name": "order_id",
                "description": "The order number.",
                "type": "string",
                "required": true
              }
            ],
            "headers": [
              {
                "name": "Authorization",
                "value": "Bearer {{secrets.ORDERS_API_KEY}}"
              }
            ],
            "silent": false
          }
        ],
        "clientTools": [],
        "mcpServers": [],
        "endCallTool": {
          "enabled": true,
          "description": "The caller has no more questions.",
          "instructions": "Thank the caller and say goodbye.",
          "deleteRoom": false
        },
        "endOfCall": {
          "enabled": false,
          "url": "",
          "headers": [],
          "llm": "openai/gpt-5.2-chat-latest",
          "reasoningEffort": "low",
          "summaryInstructions": ""
        },
        "dataCollectionFields": []
      },
      "ownerId": "LIYM4YkVTydCfM4Jm1kXpq",
      "createdAt": "2026-01-12T15:04:22Z",
      "deployedAt": "2026-01-12T15:05:31Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Update agent secrets

`PATCH /v0/projects/{projectId}/agent-builder/agents/{agentId}/secrets`

Sets and removes secrets of an Agent Builder agent. The secrets that the request does not name keep their values. The update makes no new version and does not deploy the agent. Updating secrets restarts the agent, as `RestartAgent` does. The API never returns a secret value. To list the secrets, call `AgentService.ListAgentSecrets` with the `cloudAgentId` of the agent. A request that is not valid fails with `InvalidArgument` and a `google.rpc.BadRequest` detail, with a field violation for each problem, such as `set[0].name`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Request body**

- **`set`** _(Array<AgentSecretValue>)_ (optional): The secrets to set. A secret with the name of a secret that the agent has replaces its value. An Agent Builder agent reads only environment secrets, so a secret of kind `AGENT_SECRET_KIND_FILE` fails with `InvalidArgument`.

To learn more, see [AgentSecretValue](https://docs.livekit.io/reference/api/projects/agents.md#agent-secret-value).

- **`remove`** _(Array<string>)_ (optional): The names of the secrets to remove. A name that the agent does not have is ignored. `set` and `remove` cannot both be empty, and cannot name the same secret.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}/secrets" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "set": [
      {
        "name": "ORDERS_API_KEY",
        "value": "c2stZXhhbXBsZQ=="
      }
    ]
  }'

```

**Response**

```json
{}

```

## Get agent code URL

`GET /v0/projects/{projectId}/agent-builder/agents/{agentId}/code-url`

Returns a short-lived URL that downloads the agent code of an Agent Builder agent version as a zip file. The zip holds `src/agent.py`, `pyproject.toml`, `.env.example`, a `Dockerfile`, and the project docs, so that you can run and change the agent yourself. The URL needs no credentials and is valid until `expiresAt`. The agent code holds every header value, so the call requires the `WRITE` role. A version whose configuration can't make agent code returns `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the Agent Builder agent (`AB_...`). A cloud agent ID (`CA_...`) returns `InvalidArgument`.

**Query parameters**

- **`versionId`** _(string)_ (optional): The version whose agent code to download. When empty, the current version.

- **`expirySeconds`** _(integer)_ (optional): The time that the URL stays valid, in seconds. Defaults to 900 (15 minutes) when unset or 0. The API clamps a larger value to 900, with no error. `expiresAt` gives the expiry that the API granted.

**Response fields**

- **`url`** _(string)_: A signed URL that downloads the agent code as a zip file. The URL needs no credentials and is valid until `expiresAt`.

- **`expiresAt`** _(timestamp)_: The time that the URL stops working: the time of the request plus the granted expiry, after the 15-minute clamp.

- **`versionId`** _(string)_: The version that the zip file holds.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-builder/agents/${AGENT_ID}/code-url" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "url": "https://api.livekit.cloud/v0/projects/p_f9779j5lpvh/agent-builder/agents/ab_6wq2nfk8t3r/versions/abv_m4x9pc2hz7k/code?expires=1768303800&signature=Qm7tK2xVn9pLc4Wr8ZbHs3Ye6Jd1Fa5Ug0Ni2Ok8Tw&user=LIYM4YkVTydCfM4Jm1kXpq",
  "expiresAt": "2026-01-13T11:30:00Z",
  "versionId": "abv_m4x9pc2hz7k"
}

```

## Types

Types used by these endpoints, alongside [the agent object](#the-agentbuilder-agent-object).

### AgentConfig

The configuration of an Agent Builder agent. LiveKit generates the agent's code from it when you deploy the agent. Unset properties take their default.

In instructions, `greetingInstructions` and header values, a `{{metadata.<name>}}` placeholder takes its value from the JSON metadata of the agent dispatch. The server ignores unknown properties, and does not store them.

- **`builderAgentMode`** _(string)_ (optional) - Default: `prompt_instructions`: `prompt_instructions` makes an agent that follows instructions in an open conversation. `data_collection` makes an agent that collects the data in `dataCollectionFields`, one task at a time.

Valid values: `prompt_instructions`, `data_collection`.

- **`instructions`** _(string)_ (optional): The system prompt of the agent. Can contain `{{metadata.<name>}}` placeholders. Unset uses a general voice-assistant prompt.

- **`greetUser`** _(boolean)_ (optional) - Default: `true`: If `true`, the agent speaks first when a user joins.

- **`greetingInstructions`** _(string)_ (optional) - Default: `Greet the user and offer your assistance.`: Instructions for the first thing the agent says. Used only when `greetUser` is `true`. Can contain `{{metadata.<name>}}` placeholders.

- **`allowGreetingInterrupt`** _(boolean)_ (optional) - Default: `true`: If `true`, the user can interrupt the greeting.

- **`metadata`** _(Map<string, Variable>)_ (optional): The placeholders that instructions, `greetingInstructions` and header values can use, by name. A default applies when the dispatch metadata does not set the value.

To learn more, see [Variable](#variable).

- **`modelMode`** _(string)_ (optional) - Default: `pipeline`: `pipeline` uses separate speech-to-text (stt), language (llm) and text-to-speech (tts) models. realtime uses one speech-to-speech model, set in tts.

Valid values: `pipeline`, `realtime`.

- **`stt`** _(string)_ (optional) - Default: `deepgram/nova-3`: The speech-to-text model. Pipeline mode only. A LiveKit Inference model ID, as `<provider>/<model>`.

- **`sttLanguage`** _(string)_ (optional) - Default: `en`: The language the user speaks. Pipeline mode only. A language code, for example `en`.

- **`keytermDetection`** _(boolean)_ (optional) - Default: `true`: If `true`, speech-to-text detects key terms in the speech.

- **`keyterms`** _(string)_ (optional): A comma-separated list of words and phrases that speech-to-text must recognize, such as product names.

- **`llm`** _(string)_ (optional) - Default: `google/gemma-4-31b-it`: The language model. Pipeline mode only. A LiveKit Inference model ID, as `<provider>/<model>`.

- **`llmReasoningEffort`** _(ReasoningEffort)_ (optional) - Default: `none`: The reasoning effort of llm, for a model that supports it.

To learn more, see [ReasoningEffort](#reasoning-effort).

- **`tts`** _(string)_ (optional) - Default: `cartesia/sonic-3`: In pipeline mode, the text-to-speech model. In realtime mode, the speech-to-speech model, for example `openai/gpt-realtime-2.1`. A LiveKit Inference model ID, as `<provider>/<model>`.

- **`ttsLanguage`** _(string)_ (optional) - Default: `en`: The language the agent speaks. A language code, for example `en`.

- **`ttsVoiceType`** _(string)_ (optional) - Default: `default`: `custom` if `ttsVoice` is a voice that you made with the tts provider.

Valid values: `default`, `custom`.

- **`ttsVoice`** _(string)_ (optional) - Default: `9626c31c-bec5-4cca-baa8-f8ba9e84c8bc`: The voice of the tts model. Each model has its own voice IDs.

- **`expressive`** _(boolean)_ (optional) - Default: `true`: If `true`, the agent speaks with more expression, where the tts model supports it.

- **`noiseCancellation`** _(string)_ (optional) - Default: `quail-vf-s`: The noise cancellation applied to the user's audio. Use krisp-bvc-telephony for phone calls. none turns it off.

Valid values: `quail-vf-s`, `quail-vf-l`, `quail-l`, `krisp-bvc`, `krisp-bvc-telephony`, `krisp-nc`, `none`.

- **`backgroundAudio`** _(string)_ (optional) - Default: `none`: A sound that plays behind the agent's voice.

Valid values: `none`, `office-ambience.ogg`, `forest-ambience.ogg`, `city-ambience.ogg`, `crowded-room.ogg`.

- **`httpTools`** _(Array<HttpTool>)_ (optional): HTTP requests the agent can make during the conversation.

To learn more, see [HttpTool](#http-tool).

- **`clientTools`** _(Array<ClientTool>)_ (optional): Functions the agent can call on the user's frontend, through an RPC to the user's participant.

To learn more, see [ClientTool](#client-tool).

- **`mcpServers`** _(Array<McpServer>)_ (optional): MCP servers whose tools the agent can use.

To learn more, see [McpServer](#mcp-server).

- **`endCallTool`** _(EndCallTool)_ (optional): The `endCallTool` value.

To learn more, see [EndCallTool](#end-call-tool).

- **`endOfCall`** _(EndOfCall)_ (optional): The `endOfCall` value.

To learn more, see [EndOfCall](#end-of-call).

- **`dataCollectionFields`** _(Array<DataCollectionField>)_ (optional): The data to collect, one task for each item, in order. Used only when `builderAgentMode` is `data_collection`.

To learn more, see [DataCollectionField](#data-collection-field).

### AgentVersion

A saved configuration of an Agent Builder agent. Creating the agent makes its first version, and each update makes a new one.

- **`id`** _(string)_: The `id` value.

- **`config`** _(AgentConfig)_: The configuration that the version holds.

To learn more, see [AgentConfig](#agent-config).

- **`ownerId`** _(string)_: The ID of the user who saved the version. Empty when it is not known.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

- **`deployedAt`** _(timestamp)_: When the last deployment of this version finished its build. Unset when there is no record that a deployment of this version finished. To learn which version runs, read `deployment.versionId` from `GetAgent`.

### ClientTool

- **`name`** _(string)_: The tool name the model sees, and the RPC method the agent calls on the frontend. Unique in the agent. Starts with a letter, then letters, digits, `_` and `-`.

- **`description`** _(string)_: Tells the model when to use the tool.

- **`parameters`** _(Array<ToolParameter>)_ (optional): The `parameters` value.

To learn more, see [ToolParameter](#tool-parameter).

- **`previewResponse`** _(string)_ (optional): A sample response, used when you preview the agent in the dashboard.

- **`silent`** _(boolean)_ (optional) - Default: `false`: If `true`, the agent does not tell the user that it uses the tool.

### DataCollectionField

- **`name`** _(string)_: The task name. Unique in the agent. Lowercase `snake_case`, for example `customer_name`. Not a Python keyword.

- **`taskInstructions`** _(string)_: How the agent collects this data.

- **`hasManyResults`** _(boolean)_ (optional) - Default: `false`: If `true`, the agent collects a list of results, until the user says the list is complete.

- **`resultFields`** _(Array<object>)_: The values that one result contains.

### Deployment

What runs on LiveKit Cloud for an Agent Builder agent.

- **`status`** _(DeploymentStatus)_: The `status` value.

To learn more, see [DeploymentStatus](#deployment-status).

- **`versionId`** _(string)_: The version that the running agent was built from. Empty when it is not known, or when the agent is not deployed.

- **`deployedAt`** _(timestamp)_: When the running agent was deployed.

### DeploymentStatus

The deployment state of an Agent Builder agent. When the agent runs in more than one region, the status is the one that needs attention first.

This type has these values:

- `DEPLOYMENT_STATUS_UNSPECIFIED`
- `DEPLOYMENT_STATUS_NOT_DEPLOYED`
- `DEPLOYMENT_STATUS_BUILDING`
- `DEPLOYMENT_STATUS_BUILD_FAILED`
- `DEPLOYMENT_STATUS_STARTING`
- `DEPLOYMENT_STATUS_RUNNING`
- `DEPLOYMENT_STATUS_SLEEPING`
- `DEPLOYMENT_STATUS_FAILED`
- `DEPLOYMENT_STATUS_DELETING`

### EndCallTool

A tool the agent can use to end the call.

- **`enabled`** _(boolean)_: The `enabled` value.

- **`description`** _(string)_ (optional): Tells the model when to end the call.

- **`instructions`** _(string)_ (optional): What the agent says before it ends the call.

- **`deleteRoom`** _(boolean)_ (optional) - Default: `false`: If `true`, ending the call also closes the room for all participants.

### EndOfCall

A report that the agent sends to your URL when a call ends. It contains a summary of the conversation, and for a `data_collection` agent, the collected data.

- **`enabled`** _(boolean)_: If `true`, the agent writes a summary and sends the report. A `data_collection` agent sends the collected data to url even when this is `false`.

- **`url`** _(string)_ (optional): The URL that receives the report as an HTTP POST. Required when enabled is `true`.

- **`headers`** _(Array<Header>)_ (optional): The `headers` value.

To learn more, see [Header](#header).

- **`llm`** _(string)_ (optional) - Default: `openai/gpt-5.2-chat-latest`: The model that writes the summary. A LiveKit Inference model ID, as `<provider>/<model>`.

- **`reasoningEffort`** _(ReasoningEffort)_ (optional): The reasoning effort of llm. Unset is low when enabled is `true`, and none when it is `false`.

To learn more, see [ReasoningEffort](#reasoning-effort).

- **`summaryInstructions`** _(string)_ (optional): Instructions for the summary, added to the default ones.

### Header

- **`name`** _(string)_: Starts with a letter, then letters, digits, `_` and `-`.

- **`value`** _(string)_: Can contain `{{metadata.<name>}}` placeholders. A caller who cannot update the agent reads `********` in place of the value. The API rejects `********` as a value.

### HttpTool

- **`name`** _(string)_: The tool name the model sees. Unique in the agent. Starts with a letter, then letters, digits, `_` and `-`.

- **`description`** _(string)_: Tells the model when to use the tool.

- **`method`** _(string)_ (optional) - Default: `GET`: The `method` value.

Valid values: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`.

- **`url`** _(string (uri))_: The request URL. A path segment that starts with a colon (/users/:userId) takes the value of the parameter with that name. An http or https URL.

- **`parameters`** _(Array<ToolParameter>)_ (optional): The `parameters` value.

To learn more, see [ToolParameter](#tool-parameter).

- **`headers`** _(Array<Header>)_ (optional): The `headers` value.

To learn more, see [Header](#header).

- **`silent`** _(boolean)_ (optional) - Default: `false`: If `true`, the agent does not tell the user that it uses the tool.

### McpServer

- **`name`** _(string)_: Starts with a letter, then letters, digits, `_` and `-`.

- **`url`** _(string (uri))_: The URL of the MCP server. An http or https URL.

- **`headers`** _(Array<Header>)_ (optional): The `headers` value.

To learn more, see [Header](#header).

### ReasoningEffort

This type has these values:

- `none`
- `low`
- `medium`
- `high`
- `xhigh`

### ToolParameter

- **`name`** _(string)_: The parameter name. An HTTP tool sends a parameter that its url names as a path segment (`:name`) in the path, and all others in the query (GET) or the JSON body. Starts with a letter, then letters, digits, `_` and `-`.

- **`description`** _(string)_: Tells the model what value to give.

- **`type`** _(string)_ (optional) - Default: `string`: The `type` value.

Valid values: `string`, `number`, `integer`, `boolean`.

- **`required`** _(boolean)_ (optional) - Default: `true`: If `false`, the model can omit the parameter.

### Variable

A placeholder. type is string, number or boolean; with no type, the type of default decides.

- **`type`** _(string)_ (optional): The `type` value.

Valid values: `string`, `number`, `boolean`.

- **`name`** _(string)_: Starts with a letter, then letters, digits, `_` and `-`.

- **`default`** _(string | number | boolean)_ (optional): The `default` value.
