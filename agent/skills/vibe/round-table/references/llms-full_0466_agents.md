
## Agents

## Overview

An agent on LiveKit Cloud runs the code that you deploy to it. Each agent has a production deployment, and can have named deployments beside it. For how deployment works, see [Deployment management](https://docs.livekit.io/deploy/agents/managing-deployments.md). These endpoints don't return self-hosted agents.

To deploy code to an agent, complete the following steps:

1. [Deploy the agent](#deploy-agent). The response has the `tag` value of the new version, and an `upload` object that says where to upload the source.
2. Pack the agent directory into a `.tar.gz` archive, with a `Dockerfile` at its root. Send the archive to the `upload.url` value as a `multipart/form-data` POST. Include each entry of the `upload.fields` object as a form field, and the archive in a field named `file`. The upload expires 10 minutes after the deploy.
3. [Start the build](#start-agent-build) with the same `tag` and `deployment` values.
4. Poll [List agent versions](https://docs.livekit.io/reference/api/projects/agents/versions.md#list-agent-versions) until the version with that tag value has the status `Available` or `Failed`. Some builds end without a version, for example when a later deploy replaces the build. Stop polling when [Get agent](#get-agent) shows that the deployment no longer has the status Building, or after a timeout, such as 15 minutes.

A deploy goes to the production deployment unless you set the `deployment` option to a name, such as `staging`, in the deploy and start build requests. When the agent doesn't have that [non-production deployment](https://docs.livekit.io/deploy/agents/deployments.md), the deploy creates it. To run the version of a non-production deployment on another deployment, such as production, [promote](#promote-agent) it.

Reading agents needs the Read role on the project. Creating, deploying, promoting, rolling back, and restarting them need the Write role. Deleting an agent, and setting `secrets` when you create or deploy one, need the Admin role.

To manage agents from the CLI, use the `lk agent` commands, for example `lk agent list`.

## List agents

`GET /v0/projects/{projectId}/agents`

Lists the agents of the project that run on LiveKit Cloud, in ID order, with their deployments. The list does not include self-hosted agents. The list is always one page.

Returns a list of [agents.Agent](#agents-agent) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "agentId": "CA_Rk7mQx2VbN4s",
      "agentName": "support-agent",
      "kind": "AGENT_KIND_CLOUD",
      "status": "AGENT_STATUS_RUNNING",
      "agentBuilderId": "",
      "cloud": {
        "agentId": "CA_Rk7mQx2VbN4s",
        "agentName": "support-agent",
        "version": "rT4mVq8KxN2p",
        "agentDeployments": [
          {
            "region": "us-east",
            "agentId": "",
            "status": "Running",
            "replicas": 2,
            "minReplicas": 1,
            "maxReplicas": 10,
            "cpuReq": "4",
            "curCpu": "183920451n",
            "curMem": "1288490188",
            "memReq": "4Gi",
            "memLimit": "16Gi",
            "cpuLimit": "8",
            "serverRegion": "osbxash1a",
            "events": [],
            "deployment": "",
            "version": "rT4mVq8KxN2p",
            "agentName": "support-agent",
            "deploymentEnabled": true,
            "lastScrapedAt": "2026-01-15T01:38:40Z"
          }
        ],
        "secrets": [],
        "deployedAt": "2026-01-14T18:20:05Z"
      }
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create agent

`POST /v0/projects/{projectId}/agents`

Creates an agent that runs on LiveKit Cloud, with nothing deployed. To deploy its code, call `DeployAgent`, upload the source, then call `StartAgentBuild`. A project at an agent limit of its plan returns `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

**Request body**

- **`region`** _(string)_ (optional): The region where the agent runs, such as `us-east`. Required. It must be one of the regions in `available_regions` that `GetAgentClientSettings` returns, else the API returns `InvalidArgument`.

- **`secrets`** _(Array<AgentSecretValue>)_ (optional): The secrets of the agent. Setting secrets requires the `ADMIN` role.

To learn more, see [AgentSecretValue](#agent-secret-value).

**Response fields**

- **`agentId`** _(string)_: The ID of the new agent (`CA_...`).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "region": "us-east"
  }'

```

**Response**

```json
{
  "agentId": "CA_Rk7mQx2VbN4s"
}

```

## Get agent

`GET /v0/projects/{projectId}/agents/{agentId}`

Returns an agent of the project that runs on LiveKit Cloud, with its deployments. It does not return self-hosted agents. An agent that is not in the project returns `NotFound`.

Returns the [agents.Agent](#agents-agent) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The cloud agent ID (`CA_...`). An Agent Builder agent has a `CA_` ID too, which is `cloudAgentId` in `AgentBuilderService`. The response gives its `agentBuilderId`. An Agent Builder ID (`AB_...`) returns `NotFound`.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "agent": {
    "agentId": "CA_Rk7mQx2VbN4s",
    "agentName": "support-agent",
    "kind": "AGENT_KIND_CLOUD",
    "status": "AGENT_STATUS_RUNNING",
    "agentBuilderId": "",
    "cloud": {
      "agentId": "CA_Rk7mQx2VbN4s",
      "agentName": "support-agent",
      "version": "rT4mVq8KxN2p",
      "agentDeployments": [
        {
          "region": "us-east",
          "agentId": "",
          "status": "Running",
          "replicas": 2,
          "minReplicas": 1,
          "maxReplicas": 10,
          "cpuReq": "4",
          "curCpu": "183920451n",
          "curMem": "1288490188",
          "memReq": "4Gi",
          "memLimit": "16Gi",
          "cpuLimit": "8",
          "serverRegion": "osbxash1a",
          "events": [],
          "deployment": "",
          "version": "rT4mVq8KxN2p",
          "agentName": "support-agent",
          "deploymentEnabled": true,
          "lastScrapedAt": "2026-01-15T01:38:40Z"
        }
      ],
      "secrets": [],
      "deployedAt": "2026-01-14T18:20:05Z"
    }
  }
}

```

## Delete agent

`DELETE /v0/projects/{projectId}/agents/{agentId}`

Deletes an agent that runs on LiveKit Cloud, with all of its deployments and versions, or deletes one deployment of it. An agent or a deployment that is not in the project returns `NotFound`. An Agent Builder agent returns `FailedPrecondition`: delete it with `AgentBuilderService.DeleteAgent`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Query parameters**

- **`deployment`** _(string)_ (optional): The name of a deployment of the agent. Deletes only this deployment, which cannot be `production`. When empty, deletes the agent.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Deploy agent

`POST /v0/projects/{projectId}/agents/{agentId}:deploy`

Starts a deploy of new code to an agent that runs on LiveKit Cloud. Returns where to upload the source, and the tag of the version that the build makes. Upload the source, then call `StartAgentBuild` with `tag` and the same `deployment`. A deployment that runs a version continues to run it until the build succeeds. From this call until a build ends, the deployment has the status Building, which is `AGENT_STATUS_BUILDING` for the production deployment. It stays Building until you call `StartAgentBuild`: when the upload fails, call `DeployAgent` and `StartAgentBuild` again. An Agent Builder agent returns `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Request body**

- **`deployment`** _(string)_ (optional): The name of the deployment to deploy to, such as `staging`. When empty, deploys to production. A deployment that the agent does not have is created. A name has at most 22 letters, digits, `.`, `-`, and `_`, and starts and ends with a letter or a digit.

- **`secrets`** _(Array<AgentSecretValue>)_ (optional): The secrets to set on the agent before the build. The secrets that the request does not name keep their values. Setting secrets requires the `ADMIN` role.

To learn more, see [AgentSecretValue](#agent-secret-value).

**Response fields**

- **`tag`** _(string)_: The tag of the version that the build makes, such as `HnQf7bXbhVPh`. Give it to `StartAgentBuild`.

- **`upload`** _(AgentSourceUpload)_: Where to upload the source.

To learn more, see [AgentSourceUpload](#agent-source-upload).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:deploy" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "deployment": "staging"
  }'

```

**Response**

```json
{
  "tag": "Gs5kPe7WqJ4x",
  "upload": {
    "url": "https://example-bucket.s3.us-east-1.amazonaws.com/",
    "fields": {
      "key": "p_f9779j5lpvh/CA_Rk7mQx2VbN4s/Gs5kPe7WqJ4x.tar.gz",
      "x-amz-algorithm": "AWS4-HMAC-SHA256",
      "x-amz-credential": "AKIAIOSFODNN7EXAMPLE/20260115/us-east-1/s3/aws4_request",
      "x-amz-date": "20260115T013015Z",
      "policy": "eyJleHBpcmF0aW9uIjoiMjAyNi0wMS0xNVQwMTo0MDoxNVoiLCJjb25kaXRpb25zIjpbeyJidWNrZXQiOiJsaXZla2l0LWFnZW50LXNvdXJjZXMifSx7ImtleSI6InBfZjk3NzlqNWxwdmgvQ0FfUms3bVF4MlZiTjRzL0dzNWtQZTdXcUo0eC50YXIuZ3oifSx7IngtYW16LWFsZ29yaXRobSI6IkFXUzQtSE1BQy1TSEEyNTYifSx7IngtYW16LWNyZWRlbnRpYWwiOiJBS0lBSU9TRk9ETk43RVhBTVBMRS8yMDI2MDExNS91cy1lYXN0LTEvczMvYXdzNF9yZXF1ZXN0In0seyJ4LWFtei1kYXRlIjoiMjAyNjAxMTVUMDEzMDE1WiJ9XX0=",
      "x-amz-signature": "5b1e0c9a7f3d2e8b4a6c1d0f9e8b7a6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a"
    }
  }
}

```

## Promote agent

`POST /v0/projects/{projectId}/agents/{agentId}:promote`

Promotes the version that a deployment of an agent runs to the production deployment, or to another deployment of the agent. A deployment that the agent does not have returns `NotFound`. An Agent Builder agent returns `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Request body**

- **`sourceDeployment`** _(string)_ (optional): The name of the deployment whose version the target deployment then runs. Required. It cannot be `production`.

- **`targetDeployment`** _(string)_ (optional): The name of the deployment that then runs the version. When empty or `production`, the target is the production deployment. It cannot be the same deployment as `sourceDeployment`.

**Response fields**

- **`version`** _(string)_: The version that the target deployment now runs.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:promote" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "sourceDeployment": "staging"
  }'

```

**Response**

```json
{
  "version": "Gs5kPe7WqJ4x"
}

```

## Restart agent

`POST /v0/projects/{projectId}/agents/{agentId}:restart`

Restarts an agent that runs on LiveKit Cloud. The agent keeps its version and its secrets. An agent that is not in the project returns `NotFound`. An Agent Builder agent returns `FailedPrecondition`, because the API cannot restart it.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:restart" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Rollback agent

`POST /v0/projects/{projectId}/agents/{agentId}:rollback`

Puts another version of an agent on its production deployment, such as an earlier version. An agent that is not in the project returns `NotFound`. An Agent Builder agent returns `FailedPrecondition`: to run another version of it, call `AgentBuilderService.DeployAgent` with that version.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Request body**

- **`version`** _(string)_ (optional): The version to roll back to, such as `v20250101120000`, as `ListAgentVersions` returns it. Required. A version that the agent does not have returns `NotFound`. A version whose build failed or did not finish returns `FailedPrecondition`.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:rollback" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "version": "Lw6yBn3HcZ9d"
  }'

```

**Response**

```json
{}

```

## Start agent build

`POST /v0/projects/{projectId}/agents/{agentId}:startBuild`

Builds the source that you uploaded after `DeployAgent` as a new version of the agent, and deploys the version when the build succeeds. Returns when the build is queued, and the build continues after that. To follow it, poll `ListAgentVersions` until the version with `tag` has the status `Available` or `Failed`, or until the deployment no longer builds, as `GetAgent` shows: some builds end without a version, such as a build that a later deploy replaces. Stop after a timeout too, such as 15 minutes. When the version exists, read its log with `GetAgentBuildLog`. Too many builds in a short time return `ResourceExhausted`: try again later. A build that does not start returns `FailedPrecondition`: call `DeployAgent` again.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent (`CA_...`).

**Request body**

- **`tag`** _(string)_ (optional): The tag that `DeployAgent` returned. Required. The version that the build makes has this tag. A tag that a version of the agent already has returns `AlreadyExists`.

- **`deployment`** _(string)_ (optional): The deployment that you gave to `DeployAgent`. When empty, builds for production.

- **`attributes`** _(Map<string, string>)_ (optional): The attributes of the version, such as the commit of the source. `ListAgentVersions` returns them. They take at most 3072 bytes as JSON. Larger attributes return `InvalidArgument`.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}:startBuild" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tag": "Gs5kPe7WqJ4x",
    "deployment": "staging",
    "attributes": {
      "git_branch": "main",
      "git_commit": "9f8e7d6"
    }
  }'

```

**Response**

```json
{}

```

## Types

Types used by these endpoints.

### AgentDeployment

- **`region`** _(string)_: The `region` value.

- **`agentId`** _(string)_: The `agentId` value.

- **`status`** _(string)_: The `status` value.

- **`replicas`** _(int32)_: The `replicas` value.

- **`minReplicas`** _(int32)_: The `minReplicas` value.

- **`maxReplicas`** _(int32)_: The `maxReplicas` value.

- **`cpuReq`** _(string)_: The `cpuReq` value.

- **`curCpu`** _(string)_: The `curCpu` value.

- **`curMem`** _(string)_: The `curMem` value.

- **`memReq`** _(string)_: The `memReq` value.

- **`memLimit`** _(string)_: The `memLimit` value.

- **`cpuLimit`** _(string)_: The `cpuLimit` value.

- **`serverRegion`** _(string)_: The `serverRegion` value.

- **`events`** _(Array<AgentEvent>)_: The `events` value.

To learn more, see [AgentEvent](#agent-event).

- **`deployment`** _(string)_: The `deployment` value.

- **`version`** _(string)_: The `version` value.

- **`agentName`** _(string)_: The `agentName` value.

- **`deploymentEnabled`** _(boolean)_: The `deploymentEnabled` value.

- **`lastScrapedAt`** _(timestamp)_: The `lastScrapedAt` value.

### AgentEvent

- **`type`** _(AgentEventType)_: The `type` value.

To learn more, see [AgentEventType](#agent-event-type).

- **`count`** _(int32)_: The `count` value.

- **`timestamp`** _(timestamp)_: The `timestamp` value.

### AgentEventType

This type has these values:

- `AGENT_EVENT_TYPE_UNKNOWN`
- `AGENT_EVENT_TYPE_APPLICATION_CRASHED`
- `AGENT_EVENT_TYPE_RESTARTED_HIGH_DISK_USAGE`
- `AGENT_EVENT_TYPE_RESTARTED_HIGH_MEMORY_USAGE`

### AgentInfo

- **`agentId`** _(string)_: The `agentId` value.

- **`agentName`** _(string)_: The `agentName` value.

- **`version`** _(string)_: The `version` value.

- **`agentDeployments`** _(Array<AgentDeployment>)_: The `agentDeployments` value.

To learn more, see [AgentDeployment](#agent-deployment).

- **`secrets`** _(Array<AgentSecret>)_: The `secrets` value.

To learn more, see [AgentSecret](#agent-secret).

- **`deployedAt`** _(timestamp)_: The `deployedAt` value.

### AgentKind

Where an agent runs.

This type has these values:

- `AGENT_KIND_UNSPECIFIED`
- `AGENT_KIND_CLOUD`

### agents.Agent

An agent that runs on LiveKit Cloud.

- **`agentId`** _(string)_: The cloud agent ID (`CA_...`).

- **`agentName`** _(string)_: The name that the agent registers under. A dispatch uses this name to choose the agent. Empty when LiveKit does not know it, such as before the first deploy.

- **`kind`** _(AgentKind)_: Where the agent runs.

To learn more, see [AgentKind](#agent-kind).

- **`status`** _(AgentStatus)_: The status of the agent, which is the status of its production deployment. `cloud.agentDeployments` gives the status of each deployment.

To learn more, see [AgentStatus](#agent-status).

- **`agentBuilderId`** _(string)_: The ID of the Agent Builder agent (`AB_...`) that runs as this agent. Empty for an agent that you deploy from code.

- **`cloud`** _(AgentInfo)_: The cloud agent, with a deployment for each region where it runs. Set when `kind` is `AGENT_KIND_CLOUD`. `version`, `agentName` and `deployedAt` are empty when LiveKit does not know them, such as before the first deploy. `secrets` is always empty.

To learn more, see [AgentInfo](#agent-info).

### AgentSecret

- **`name`** _(string)_: The `name` value.

- **`value`** _(string (byte))_: The `value` value.

- **`createdAt`** _(timestamp)_: The `createdAt` value.

- **`updatedAt`** _(timestamp)_: The `updatedAt` value.

- **`kind`** _(AgentSecretKind)_: The `kind` value.

To learn more, see [AgentSecretKind](#agent-secret-kind).

- **`deployments`** _(Array<string>)_: The `deployments` value.

### AgentSecretKind

This type has these values:

- `AGENT_SECRET_KIND_UNKNOWN`
- `AGENT_SECRET_KIND_ENVIRONMENT`
- `AGENT_SECRET_KIND_FILE`

### AgentSecretValue

A secret to set on an agent, with its value.

- **`name`** _(string)_ (optional): The name of the secret, at most 70 characters. The name of an environment variable has letters, digits, and `_`, and does not start with a digit. The name of a file has letters, digits, `.`, `-`, and `_`. LiveKit Cloud sets some variables on each agent itself, such as `LIVEKIT_URL`, and ignores a secret with one of their names.

- **`value`** _(string (byte))_ (optional): The value of the secret, from 1 byte to 16 KiB. In JSON, the value is base64-encoded.

- **`kind`** _(AgentSecretKind)_ (optional): How the agent gets the secret: `AGENT_SECRET_KIND_ENVIRONMENT` or `AGENT_SECRET_KIND_FILE`. Unset means `AGENT_SECRET_KIND_ENVIRONMENT`.

To learn more, see [AgentSecretKind](#agent-secret-kind).

### AgentSourceUpload

Where to upload the source of an agent for a deploy. Send the source as a gzipped tarball of the agent directory, with a `Dockerfile` at its root, in a `multipart/form-data` POST to `url`: first each of `fields`, then the tarball in a field named `file`. The upload expires 10 minutes after `DeployAgent` returns.

- **`url`** _(string)_: The URL to POST the source to.

- **`fields`** _(Map<string, string>)_: The form fields to send before the file, with their values as they are.

### AgentStatus

The status of an agent.

This type has these values:

- `AGENT_STATUS_UNSPECIFIED`
- `AGENT_STATUS_NOT_DEPLOYED`
- `AGENT_STATUS_BUILDING`
- `AGENT_STATUS_BUILD_FAILED`
- `AGENT_STATUS_STARTING`
- `AGENT_STATUS_RUNNING`
- `AGENT_STATUS_SLEEPING`
- `AGENT_STATUS_FAILED`
- `AGENT_STATUS_DELETING`
- `AGENT_STATUS_SUSPENDED`
