
## Agent client settings

## Overview

The agent client settings are what a client reads before it creates or deploys an agent, such as `available_regions`, the regions where the project can deploy an agent. For how regions work, see [Agent deployment](https://docs.livekit.io/deploy/admin/regions/agent-deployment.md).

This endpoint needs the Read role on the project.

## Get agent client settings

`GET /v0/projects/{projectId}/agent-client-settings`

Returns the settings that a client reads before it creates or deploys an agent on LiveKit Cloud, such as the regions where the project can deploy an agent.

Returns the full list of [SettingsParam](#settings-param) objects.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agent-client-settings" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "params": [
    {
      "name": "available_regions",
      "value": "us-east,us-west,eu-central,ap-south"
    }
  ]
}

```

## Types

Types used by these endpoints.

### SettingsParam

- **`name`** _(string)_: The `name` value.

- **`value`** _(string)_: The `value` value.
