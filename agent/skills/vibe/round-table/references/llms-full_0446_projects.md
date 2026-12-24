
## Projects

## Overview

A project has its own API keys, settings, and members.

Set the data region with `userDataRegion` when you create the project. You can't change it later, so create a new project to use a different region. Omit the field to use the default region.

Getting a project needs any role on it. Updating and deleting a project need the Admin role. Any signed-in user can create a project.

To call these endpoints from the CLI, use the `lk project list`, `get`, `create`, `update`, and `delete` commands, for example `lk project list`.

## The project object

A LiveKit Cloud project. Members and domains are separate list resources and are not embedded here.

- **`id`** _(string)_: The project ID (`p_...`).

- **`name`** _(string)_: The project name.

- **`workspaceId`** _(string)_: The workspace that holds the project (`wo_...`).

- **`createdAt`** _(timestamp)_: When the project was created.

- **`webhooks`** _(Array<Webhook>)_: The webhook destinations for the project.

To learn more, see [Webhook](https://docs.livekit.io/reference/api/projects/webhooks.md#the-webhook-object).

- **`creatorId`** _(string)_: The user who created the project.

- **`subdomain`** _(string)_: The project subdomain, which forms `url`.

- **`enableAnalytics`** _(boolean)_: The `enableAnalytics` value.

- **`analyticsAccessKey`** _(string)_: Deprecated: always empty. The key is internal to LiveKit Cloud analytics.

- **`enableAutoCreate`** _(boolean)_: True lets the first participant to join a room that does not yet exist create it.

- **`enableRemoteUnmute`** _(boolean)_: True lets an admin unmute the tracks of another participant.

- **`enableEnhancedNoiseCancellation`** _(boolean)_: True applies enhanced noise cancellation to inbound audio.

- **`enableHostedAgents`** _(boolean)_: True lets the project run agents on LiveKit Cloud.

- **`preferences`** _(ProjectPreferences)_: The UI and feature settings for the project.

To learn more, see [ProjectPreferences](#project-preferences).

- **`enabledCodecs`** _(Array<string>)_: The media codecs the project allows, by MIME type, such as `video/VP9`.

- **`pinnedRegions`** _(Array<string>)_: The regions the project pins its traffic to. Empty leaves it unpinned.

- **`egressClusterId`** _(string)_: The egress cluster the project runs egress on.

- **`enableSafeMode`** _(boolean)_: The `enableSafeMode` value.

- **`enableUserDataRecording`** _(boolean)_: True when the project records traces, transcripts, and audio from agent sessions for agent observability.

- **`enableUserDataTraining`** _(boolean)_: True lets LiveKit use the observability data from this project to improve models and services.

- **`userDataRegion`** _(string)_: The region where the project stores and processes session analytics and agent observability data. It is set when the project is created and cannot be changed.

- **`userDataLifetimeDays`** _(int32)_: The `userDataLifetimeDays` value.

- **`enableSipCustomDomain`** _(boolean)_: The `enableSipCustomDomain` value.

- **`requireExplicitDispatch`** _(boolean)_: True rejects an agent server that registers without an explicit agent name, which keeps an accidental auto-dispatch server from connecting.

- **`isPrivate`** _(boolean)_: True when the project keeps its own member list instead of taking the members of its workspace.

- **`enablePiiRedaction`** _(boolean)_: True redacts PII from the recorded session data.

- **`piiRedactionCategories`** _(Array<PIIRedactionCategory>)_: The categories to redact when `enablePiiRedaction` is `true`. When empty, the project uses its saved categories, or the default categories that apply when you turn on redaction. An empty list never means that nothing is redacted.

To learn more, see [PIIRedactionCategory](#pii-redaction-category).

- **`enableInferenceRegionRestriction`** _(boolean)_: True restricts inference to the models in the same data region as the project.

- **`url`** _(string)_: The LiveKit server URL of the project (`wss://...`). The API derives it from `subdomain`.

- **`enableHostedAgentLogs`** _(boolean)_: When `true`, LiveKit Cloud retains the logs from all agents in the project. When the project has no value for this setting, it uses the value of `enableUserDataRecording`.

**The project object**

```json
{
  "id": string,
  "name": string,
  "workspaceId": string,
  "createdAt": timestamp,
  "webhooks": Array<Webhook>,
  "creatorId": string,
  "subdomain": string,
  "enableAnalytics": boolean,
  "analyticsAccessKey": string,
  "enableAutoCreate": boolean,
  "enableRemoteUnmute": boolean,
  "enableEnhancedNoiseCancellation": boolean,
  "enableHostedAgents": boolean,
  "preferences": ProjectPreferences,
  "enabledCodecs": Array<string>,
  "pinnedRegions": Array<string>,
  "egressClusterId": string,
  "enableSafeMode": boolean,
  "enableUserDataRecording": boolean,
  "enableUserDataTraining": boolean,
  "userDataRegion": string,
  "userDataLifetimeDays": int32,
  "enableSipCustomDomain": boolean,
  "requireExplicitDispatch": boolean,
  "isPrivate": boolean,
  "enablePiiRedaction": boolean,
  "piiRedactionCategories": Array<PIIRedactionCategory>,
  "enableInferenceRegionRestriction": boolean,
  "url": string,
  "enableHostedAgentLogs": boolean
}

```

## List projects

`GET /v0/projects`

Lists projects, ordered by project ID. When you set no filter, the list has the projects that you are a member of. A pending invite does not make you a member.

Returns a list of [Project](#the-project-object) objects, with a `pageInfo` cursor.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`workspaceId`** _(string)_ (optional): The workspace to list projects from. Private projects that you are not a member of are left out. When `workspaceId` and `memberId` are both empty, the response lists the projects that you are a member of. If you set both, the request fails with `InvalidArgument`.

- **`memberId`** _(string)_ (optional): The member to list projects for. It must be your own user ID. Another user ID returns `PermissionDenied`.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "p_f9779j5lpvh",
      "name": "acme-prod",
      "workspaceId": "wo_72j408f3kqn",
      "createdAt": "2025-11-03T09:16:40Z",
      "webhooks": [
        {
          "id": "g6XsddOuxpVhFTCdEAqBCL",
          "name": "order-events",
          "url": "https://example.com/hooks/livekit",
          "signingKey": "APIeU7rRlbo7Xp1",
          "filterParams": {
            "includeEvents": [
              "room_started",
              "room_finished"
            ],
            "excludeEvents": []
          }
        }
      ],
      "creatorId": "LIYM4YkVTydCfM4Jm1kXpq",
      "subdomain": "acme-prod-7f3k2a9x",
      "enableAnalytics": true,
      "analyticsAccessKey": "AYS_9CRfFhI9ossg",
      "enableAutoCreate": true,
      "enableRemoteUnmute": false,
      "enableEnhancedNoiseCancellation": true,
      "enableHostedAgents": true,
      "preferences": {
        "hideOnboarding": true,
        "discoverableByDomain": false,
        "joinableByDomain": false,
        "hideSampleAppGallery": false,
        "disableTokenEndpoint": true,
        "tokenEndpointKey": "",
        "sfuAllowPause": true,
        "enableEgressBackupStorage": false,
        "featureFlags": {},
        "enableEgressAutoRetry": false,
        "hipaaCompliant": false,
        "roomConfigurations": {}
      },
      "enabledCodecs": [
        "audio/red",
        "audio/opus",
        "video/H264",
        "video/VP8",
        "video/VP9",
        "video/AV1"
      ],
      "pinnedRegions": [],
      "egressClusterId": "",
      "enableSafeMode": false,
      "enableUserDataRecording": true,
      "enableUserDataTraining": false,
      "userDataRegion": "us",
      "userDataLifetimeDays": 0,
      "enableSipCustomDomain": false,
      "requireExplicitDispatch": true,
      "isPrivate": true,
      "enablePiiRedaction": true,
      "piiRedactionCategories": [
        "PII_REDACTION_CATEGORY_EMAIL_ADDRESS",
        "PII_REDACTION_CATEGORY_PHONE_NUMBER",
        "PII_REDACTION_CATEGORY_CREDIT_CARD"
      ],
      "enableInferenceRegionRestriction": false,
      "url": "wss://acme-prod-7f3k2a9x.livekit.cloud",
      "enableHostedAgentLogs": true
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Create project

`POST /v0/projects`

Creates a project. You become a member of the project with the admin role (`3`), and the API creates an API key that you own. When `workspaceId` is empty, the API also creates a workspace with the same name as the project, and you are its only member. When `isPrivate` is `false` and you set `workspaceId`, every member of the workspace becomes a member of the project, with their workspace role. A `subdomain` that another project uses returns `AlreadyExists`. When you reach the limit of free projects that you can create, or the project limit of the workspace plan, the request fails with `FailedPrecondition`. When you sign in only by email link and have never created a project, LiveKit Cloud can ask you to check a card on the dashboard before your first free project. The request then fails with `FailedPrecondition` and a `CardCheckRequired` detail. The call is not idempotent: when `subdomain` is empty, a retry creates a second project.

Returns the [Project](#the-project-object) object.

**Request body**

The project to create. An unset field keeps its default: `enableAnalytics`, `enableAutoCreate`, and `disableTokenEndpoint` are `true`, and the other boolean fields are `false`.

- **`workspaceId`** _(string)_ (optional): The workspace to create the project in. When empty, a new workspace is created for the project. On `POST /v0/workspaces/{workspaceId}/projects`, the project goes in the workspace in the path, and this field must be empty or match it.

- **`name`** _(string)_ (optional): The project name.

- **`subdomain`** _(string)_ (optional): The project subdomain. When empty, one is generated from `name`.

- **`isPrivate`** _(boolean)_ (optional): True gives the project its own member list instead of the members of its workspace.

- **`members`** _(Array<CreateProjectMember>)_ (optional): The members of a private project. Ignored when `isPrivate` is `false`. Each user must be a member of the workspace, or the request fails with `NotFound`. A new workspace has only you as a member.

To learn more, see [CreateProjectMember](#create-project-member).

- **`userDataRegion`** _(string)_ (optional): The region where the project stores session data. You can set it only when you create the project. When empty, the project uses the default region.

- **`customDomain`** _(string)_ (optional): A custom domain to add to the project.

- **`enableAnalytics`** _(boolean)_ (optional): True turns on analytics for the project. Defaults to `true`.

- **`enableAutoCreate`** _(boolean)_ (optional): True lets the first participant to join a room that does not yet exist create it.

- **`enableRemoteUnmute`** _(boolean)_ (optional): True lets an admin unmute the tracks of another participant.

- **`enabledCodecs`** _(Array<string>)_ (optional): The media codecs the project allows, by MIME type, such as `video/VP9`.

- **`egressClusterId`** _(string)_ (optional): The egress cluster for the project. Only LiveKit staff can set it. For any other caller, a non-default value returns `PermissionDenied`.

- **`enableHostedAgents`** _(boolean)_ (optional): True when hosted agents are enabled for the project. Only LiveKit staff can set it. For any other caller, a non-default value returns `PermissionDenied`.

- **`enableUserDataRecording`** _(boolean)_ (optional): Agent observability: when `true`, the project captures traces, transcripts, and audio from agent sessions for debugging. Defaults to `true`, as it does for a project created in the dashboard. Set it to `false` to turn it off. You can change it later with `UpdateProject`, or in the dashboard under the project's settings. While it is off, a session read that finds no data returns `FailedPrecondition` with an `ObservabilityDisabled` detail. This applies to a recording, and to the first unfiltered page of a transcript, traces, or metrics. Logs and log patterns have a different rule: see `enableHostedAgentLogs`.

- **`enableHostedAgentLogs`** _(boolean)_ (optional): When `true`, LiveKit Cloud retains the logs from all agents in the project. Defaults to `true`. When this setting and `enableUserDataRecording` are both `false`, a read of logs or log patterns returns `FailedPrecondition` with an `ObservabilityDisabled` detail.

- **`enableUserDataTraining`** _(boolean)_ (optional): True lets LiveKit use the observability data from this project to improve models and services.

- **`requireExplicitDispatch`** _(boolean)_ (optional): True rejects an agent server that registers without an explicit agent name.

- **`enablePiiRedaction`** _(boolean)_ (optional): True redacts PII from the recorded session data.

- **`piiRedactionCategories`** _(Array<PIIRedactionCategory>)_ (optional): The categories to redact. When empty and `enablePiiRedaction` is `true`, the API applies the default categories.

To learn more, see [PIIRedactionCategory](#pii-redaction-category).

- **`enableInferenceRegionRestriction`** _(boolean)_ (optional): True restricts inference to the models in the same data region as the project.

- **`pinnedRegions`** _(Array<string>)_ (optional): The SFU regions to pin the project to. When empty, the project has no pinned regions.

- **`hideOnboarding`** _(boolean)_ (optional): True hides the onboarding instructions on the project dashboard.

- **`discoverableByDomain`** _(boolean)_ (optional): When `true`, adds your email domain to the project.

- **`joinableByDomain`** _(boolean)_ (optional): When `true`, adds your email domain to the project.

- **`hideSampleAppGallery`** _(boolean)_ (optional): True hides the sample app gallery on the project dashboard.

- **`disableTokenEndpoint`** _(boolean)_ (optional): True turns off the sandbox token endpoint for the project.

- **`tokenEndpointKey`** _(string)_ (optional): The API key that signs the tokens from the sandbox token endpoint of the project.

- **`sfuAllowPause`** _(boolean)_ (optional): True lets the SFU pause video tracks when subscribers are congested.

- **`enableEgressBackupStorage`** _(boolean)_ (optional): True keeps an egress that fails to upload in LiveKit backup storage for 7 days.

- **`enableEgressAutoRetry`** _(boolean)_ (optional): True retries a failed egress automatically.

- **`featureFlags`** _(Map<string, string>)_ (optional): The feature flags to set on the project, by name. The API ignores a flag with an empty value.

- **`roomConfigs`** _(Array<RoomConfiguration>)_ (optional): The room configurations of the project.

To learn more, see [RoomConfiguration](https://docs.livekit.io/reference/other/roomservice-api.md#roomconfiguration).

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "workspaceId": "wo_72j408f3kqn",
    "name": "acme-prod",
    "userDataRegion": "us",
    "isPrivate": true
  }'

```

**Response**

```json
{
  "project": {
    "id": "p_f9779j5lpvh",
    "name": "acme-prod",
    "workspaceId": "wo_72j408f3kqn",
    "createdAt": "2025-11-03T09:16:40Z",
    "webhooks": [],
    "creatorId": "LIYM4YkVTydCfM4Jm1kXpq",
    "subdomain": "acme-prod-7f3k2a9x",
    "enableAnalytics": true,
    "analyticsAccessKey": "AYS_9CRfFhI9ossg",
    "enableAutoCreate": true,
    "enableRemoteUnmute": false,
    "enableEnhancedNoiseCancellation": true,
    "enableHostedAgents": false,
    "preferences": {
      "hideOnboarding": true,
      "discoverableByDomain": false,
      "joinableByDomain": false,
      "hideSampleAppGallery": false,
      "disableTokenEndpoint": true,
      "tokenEndpointKey": "",
      "sfuAllowPause": true,
      "enableEgressBackupStorage": false,
      "featureFlags": {},
      "enableEgressAutoRetry": false,
      "hipaaCompliant": false,
      "roomConfigurations": {}
    },
    "enabledCodecs": [
      "audio/red",
      "audio/opus",
      "video/H264",
      "video/VP8",
      "video/VP9",
      "video/AV1"
    ],
    "pinnedRegions": [],
    "egressClusterId": "",
    "enableSafeMode": false,
    "enableUserDataRecording": true,
    "enableUserDataTraining": false,
    "userDataRegion": "us",
    "userDataLifetimeDays": 0,
    "enableSipCustomDomain": false,
    "requireExplicitDispatch": false,
    "isPrivate": true,
    "enablePiiRedaction": false,
    "piiRedactionCategories": [
      "PII_REDACTION_CATEGORY_EMAIL_ADDRESS",
      "PII_REDACTION_CATEGORY_PHONE_NUMBER",
      "PII_REDACTION_CATEGORY_CREDIT_CARD"
    ],
    "enableInferenceRegionRestriction": false,
    "url": "wss://acme-prod-7f3k2a9x.livekit.cloud",
    "enableHostedAgentLogs": true
  }
}

```

## Get project

`GET /v0/projects/{projectId}`

Returns a project with its settings and its webhooks. A project that you cannot see returns `NotFound`.

Returns the [Project](#the-project-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "project": {
    "id": "p_f9779j5lpvh",
    "name": "acme-prod",
    "workspaceId": "wo_72j408f3kqn",
    "createdAt": "2025-11-03T09:16:40Z",
    "webhooks": [
      {
        "id": "g6XsddOuxpVhFTCdEAqBCL",
        "name": "order-events",
        "url": "https://example.com/hooks/livekit",
        "signingKey": "APIeU7rRlbo7Xp1",
        "filterParams": {
          "includeEvents": [
            "room_started",
            "room_finished"
          ],
          "excludeEvents": []
        }
      }
    ],
    "creatorId": "LIYM4YkVTydCfM4Jm1kXpq",
    "subdomain": "acme-prod-7f3k2a9x",
    "enableAnalytics": true,
    "analyticsAccessKey": "AYS_9CRfFhI9ossg",
    "enableAutoCreate": true,
    "enableRemoteUnmute": false,
    "enableEnhancedNoiseCancellation": true,
    "enableHostedAgents": true,
    "preferences": {
      "hideOnboarding": true,
      "discoverableByDomain": false,
      "joinableByDomain": false,
      "hideSampleAppGallery": false,
      "disableTokenEndpoint": true,
      "tokenEndpointKey": "",
      "sfuAllowPause": true,
      "enableEgressBackupStorage": false,
      "featureFlags": {},
      "enableEgressAutoRetry": false,
      "hipaaCompliant": false,
      "roomConfigurations": {}
    },
    "enabledCodecs": [
      "audio/red",
      "audio/opus",
      "video/H264",
      "video/VP8",
      "video/VP9",
      "video/AV1"
    ],
    "pinnedRegions": [],
    "egressClusterId": "",
    "enableSafeMode": false,
    "enableUserDataRecording": true,
    "enableUserDataTraining": false,
    "userDataRegion": "us",
    "userDataLifetimeDays": 0,
    "enableSipCustomDomain": false,
    "requireExplicitDispatch": true,
    "isPrivate": true,
    "enablePiiRedaction": true,
    "piiRedactionCategories": [
      "PII_REDACTION_CATEGORY_EMAIL_ADDRESS",
      "PII_REDACTION_CATEGORY_PHONE_NUMBER",
      "PII_REDACTION_CATEGORY_CREDIT_CARD"
    ],
    "enableInferenceRegionRestriction": false,
    "url": "wss://acme-prod-7f3k2a9x.livekit.cloud",
    "enableHostedAgentLogs": true
  }
}

```

## Update project

`PATCH /v0/projects/{projectId}`

Updates the settings of a project, and returns the updated project. A field that you do not set keeps its value. When you change `isPrivate` from `false` to `true`, the API removes every member of the project except you and the users in `members`, and you get the admin role (`3`). When you change `isPrivate` from `true` to `false`, every member of the workspace becomes a member of the project, with their workspace role. A user in `members` who is not a member of the workspace returns `NotFound`. A `subdomain` that another project uses returns `AlreadyExists`.

Returns the [Project](#the-project-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

The changes to a project. An unset optional field keeps its value. To change a webhook, use `UpdateWebhook`.

- **`name`** _(string)_ (optional): The project name.

- **`subdomain`** _(string)_ (optional): The project subdomain, which forms the server URL.

- **`customDomain`** _(string)_ (optional): A custom domain to add to the project.

- **`enableAnalytics`** _(boolean)_ (optional): True turns on analytics for the project.

- **`enableAutoCreate`** _(boolean)_ (optional): True lets the first participant to join a room that does not yet exist create it.

- **`enableRemoteUnmute`** _(boolean)_ (optional): True lets an admin unmute the tracks of another participant.

- **`enabledCodecs`** _(Array<string>)_ (optional): The media codecs the project allows, by MIME type, such as `video/VP9`.

- **`egressClusterId`** _(string)_ (optional): The egress cluster for the project. Only LiveKit staff can change it. For any other caller, a value that differs from the current one returns `PermissionDenied`.

- **`enableHostedAgents`** _(boolean)_ (optional): True when hosted agents are enabled for the project. Only LiveKit staff can change it. For any other caller, a value that differs from the current one returns `PermissionDenied`.

- **`enableUserDataRecording`** _(boolean)_ (optional): When `true`, the project records traces, transcripts, and audio from agent sessions for agent observability. Data recorded earlier stays readable. Logs and log patterns have a different rule: see `enableHostedAgentLogs`.

- **`enableHostedAgentLogs`** _(boolean)_ (optional): When `true`, LiveKit Cloud retains the logs from all agents in the project. When this setting and `enableUserDataRecording` are both `false`, a read of logs or log patterns returns `FailedPrecondition` with an `ObservabilityDisabled` detail.

- **`requireExplicitDispatch`** _(boolean)_ (optional): True rejects an agent server that registers without an explicit agent name.

- **`isPrivate`** _(boolean)_ (optional): True gives the project its own member list instead of the members of its workspace.

- **`members`** _(Array<CreateProjectMember>)_ (optional): The members to keep when the project becomes private. You keep the admin role.

To learn more, see [CreateProjectMember](#create-project-member).

- **`enablePiiRedaction`** _(boolean)_ (optional): True redacts PII from the recorded session data.

- **`piiRedactionCategories`** _(Array<PIIRedactionCategory>)_ (optional): The categories to redact. A non-empty list replaces the saved categories. The API ignores an empty list, so you cannot clear the categories this way. When you turn on redaction and the project has no saved categories, the API applies the default categories.

To learn more, see [PIIRedactionCategory](#pii-redaction-category).

- **`enableInferenceRegionRestriction`** _(boolean)_ (optional): True restricts inference to the models in the same data region as the project.

- **`hideOnboarding`** _(boolean)_ (optional): True hides the onboarding instructions on the project dashboard.

- **`discoverableByDomain`** _(boolean)_ (optional): When `true`, adds your email domain to the project.

- **`joinableByDomain`** _(boolean)_ (optional): When `true`, adds your email domain to the project.

- **`hideSampleAppGallery`** _(boolean)_ (optional): True hides the sample app gallery on the project dashboard.

- **`disableTokenEndpoint`** _(boolean)_ (optional): True turns off the sandbox token endpoint for the project.

- **`tokenEndpointKey`** _(string)_ (optional): The API key that signs the tokens from the sandbox token endpoint of the project.

- **`sfuAllowPause`** _(boolean)_ (optional): True lets the SFU pause video tracks when subscribers are congested.

- **`enableEgressBackupStorage`** _(boolean)_ (optional): True keeps an egress that fails to upload in LiveKit backup storage for 7 days.

- **`enableEgressAutoRetry`** _(boolean)_ (optional): True retries a failed egress automatically.

- **`featureFlags`** _(Map<string, string>)_ (optional): The feature flags to change, by name. The API sets each flag that you send, and removes a flag that you send with an empty value. The flags that you do not send do not change.

- **`roomConfigsToUpsert`** _(Array<RoomConfiguration>)_ (optional): Room configurations to add to the project. A configuration replaces the one with the same name. A configuration without a name is ignored.

To learn more, see [RoomConfiguration](https://docs.livekit.io/reference/other/roomservice-api.md#roomconfiguration).

- **`roomConfigsToDelete`** _(Array<string>)_ (optional): The names of the room configurations to remove from the project.

- **`pinnedRegions`** _(PinnedRegions)_ (optional): The SFU regions to pin the project to. When unset, the pins do not change. A set message replaces the pins, so an empty `regions` list removes all pins. This field is different from `userDataRegion`, which sets where the project keeps its session data.

To learn more, see [PinnedRegions](#pinned-regions).

- **`enableUserDataTraining`** _(boolean)_ (optional): True lets LiveKit use the observability data from this project to improve models and services.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "enableAnalytics": true,
    "enableUserDataRecording": true,
    "enablePiiRedaction": true
  }'

```

**Response**

```json
{
  "project": {
    "id": "p_f9779j5lpvh",
    "name": "acme-prod",
    "workspaceId": "wo_72j408f3kqn",
    "createdAt": "2025-11-03T09:16:40Z",
    "webhooks": [
      {
        "id": "g6XsddOuxpVhFTCdEAqBCL",
        "name": "order-events",
        "url": "https://example.com/hooks/livekit",
        "signingKey": "APIeU7rRlbo7Xp1",
        "filterParams": {
          "includeEvents": [
            "room_started",
            "room_finished"
          ],
          "excludeEvents": []
        }
      }
    ],
    "creatorId": "LIYM4YkVTydCfM4Jm1kXpq",
    "subdomain": "acme-prod-7f3k2a9x",
    "enableAnalytics": true,
    "analyticsAccessKey": "AYS_9CRfFhI9ossg",
    "enableAutoCreate": true,
    "enableRemoteUnmute": false,
    "enableEnhancedNoiseCancellation": true,
    "enableHostedAgents": true,
    "preferences": {
      "hideOnboarding": true,
      "discoverableByDomain": false,
      "joinableByDomain": false,
      "hideSampleAppGallery": false,
      "disableTokenEndpoint": true,
      "tokenEndpointKey": "",
      "sfuAllowPause": true,
      "enableEgressBackupStorage": false,
      "featureFlags": {},
      "enableEgressAutoRetry": false,
      "hipaaCompliant": false,
      "roomConfigurations": {}
    },
    "enabledCodecs": [
      "audio/red",
      "audio/opus",
      "video/H264",
      "video/VP8",
      "video/VP9",
      "video/AV1"
    ],
    "pinnedRegions": [],
    "egressClusterId": "",
    "enableSafeMode": false,
    "enableUserDataRecording": true,
    "enableUserDataTraining": false,
    "userDataRegion": "us",
    "userDataLifetimeDays": 0,
    "enableSipCustomDomain": false,
    "requireExplicitDispatch": true,
    "isPrivate": true,
    "enablePiiRedaction": true,
    "piiRedactionCategories": [
      "PII_REDACTION_CATEGORY_EMAIL_ADDRESS",
      "PII_REDACTION_CATEGORY_PHONE_NUMBER",
      "PII_REDACTION_CATEGORY_CREDIT_CARD"
    ],
    "enableInferenceRegionRestriction": false,
    "url": "wss://acme-prod-7f3k2a9x.livekit.cloud",
    "enableHostedAgentLogs": true
  }
}

```

## Delete project

`DELETE /v0/projects/{projectId}`

Deletes a project, with its API keys, its webhooks, and its member list. You cannot undo the delete. Another project can then use the subdomain. A retry returns `NotFound`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Types

Types used by these endpoints, alongside [the project object](#the-project-object).

### CreateProjectMember

A user and the role that the user gets on a project.

- **`userId`** _(string)_ (optional): The user to add. They must already be a member of the workspace.

- **`role`** _(int32)_ (optional): The role of the user: `0` invited, `1` read, `2` write, `3` admin.

### FilterParams

- **`includeEvents`** _(Array<string>)_ (optional): The `includeEvents` value.

- **`excludeEvents`** _(Array<string>)_ (optional): The `excludeEvents` value.

### PageInfo

The paging state of a list response.

- **`nextCursor`** _(string)_: The cursor of the next page. To get the next page, send it as `cursor` in the next request. Empty on the last page.

- **`hasMore`** _(boolean)_: True when another page follows this one.

### PIIRedactionCategory

The types of personally identifiable information (PII) a project can redact.

Choose the categories with `piiRedactionCategories` on a project. When that list is empty and `enablePiiRedaction` is `true`, the project redacts a default set.

Each name maps to the identifier the redaction model emits: strip the `PII_REDACTION_CATEGORY_` prefix and lowercase the rest.

This type has these values:

- `PII_REDACTION_CATEGORY_UNSPECIFIED`
- `PII_REDACTION_CATEGORY_ACCOUNT_NUMBER`
- `PII_REDACTION_CATEGORY_AGE`
- `PII_REDACTION_CATEGORY_BANK_ACCOUNT`
- `PII_REDACTION_CATEGORY_DATE`
- `PII_REDACTION_CATEGORY_DOB`
- `PII_REDACTION_CATEGORY_DRIVER_LICENSE`
- `PII_REDACTION_CATEGORY_EDUCATION_LEVEL`
- `PII_REDACTION_CATEGORY_EMAIL_ADDRESS`
- `PII_REDACTION_CATEGORY_GOVERNMENT_ID`
- `PII_REDACTION_CATEGORY_HEALTHCARE_NUMBER`
- `PII_REDACTION_CATEGORY_IP_ADDRESS`
- `PII_REDACTION_CATEGORY_LICENSE_PLATE`
- `PII_REDACTION_CATEGORY_LOCATION`
- `PII_REDACTION_CATEGORY_LOCATION_ADDRESS`
- `PII_REDACTION_CATEGORY_LOCATION_CITY`
- `PII_REDACTION_CATEGORY_LOCATION_COORDINATE`
- `PII_REDACTION_CATEGORY_LOCATION_COUNTRY`
- `PII_REDACTION_CATEGORY_LOCATION_STATE`
- `PII_REDACTION_CATEGORY_LOCATION_ZIP`
- `PII_REDACTION_CATEGORY_NAME`
- `PII_REDACTION_CATEGORY_NAME_GIVEN`
- `PII_REDACTION_CATEGORY_NAME_FAMILY`
- `PII_REDACTION_CATEGORY_NUMERICAL_PII`
- `PII_REDACTION_CATEGORY_OCCUPATION`
- `PII_REDACTION_CATEGORY_ORIGIN`
- `PII_REDACTION_CATEGORY_PASSPORT_NUMBER`
- `PII_REDACTION_CATEGORY_PASSWORD`
- `PII_REDACTION_CATEGORY_PHONE_NUMBER`
- `PII_REDACTION_CATEGORY_ROUTING_NUMBER`
- `PII_REDACTION_CATEGORY_SSN`
- `PII_REDACTION_CATEGORY_SWIFT_CODE`
- `PII_REDACTION_CATEGORY_URL`
- `PII_REDACTION_CATEGORY_USERNAME`
- `PII_REDACTION_CATEGORY_VEHICLE_ID`
- `PII_REDACTION_CATEGORY_CREDIT_CARD`
- `PII_REDACTION_CATEGORY_CREDIT_CARD_EXPIRATION`
- `PII_REDACTION_CATEGORY_CVV`
- `PII_REDACTION_CATEGORY_LANGUAGE`
- `PII_REDACTION_CATEGORY_ORGANIZATION`
- `PII_REDACTION_CATEGORY_POLITICAL_AFFILIATION`
- `PII_REDACTION_CATEGORY_RELIGION`

### PinnedRegions

A set of SFU regions to pin a project to. A set message with an empty `regions` list removes all pins.

- **`regions`** _(Array<string>)_ (optional): The regions to pin the project traffic to. An empty list clears the pins.

### ProjectPreferences

The UI and feature settings of a project.

- **`hideOnboarding`** _(boolean)_: True hides the onboarding instructions on the project dashboard.

- **`discoverableByDomain`** _(boolean)_: True lets people with the same email domain as the project owner find the project when they sign up.

- **`joinableByDomain`** _(boolean)_: True lets people with the same email domain join the project.

- **`hideSampleAppGallery`** _(boolean)_: True hides the sample app gallery on the project dashboard.

- **`disableTokenEndpoint`** _(boolean)_: True turns off the sandbox token endpoint for the project.

- **`tokenEndpointKey`** _(string)_: The `tokenEndpointKey` value.

- **`sfuAllowPause`** _(boolean)_: True lets the SFU pause video tracks when subscribers are congested.

- **`enableEgressBackupStorage`** _(boolean)_: True keeps an egress that fails to upload in LiveKit backup storage for 7 days. The `egress_ended` webhook event carries the file location.

- **`featureFlags`** _(Map<string, string>)_: The `featureFlags` value.

- **`enableEgressAutoRetry`** _(boolean)_: The `enableEgressAutoRetry` value.

- **`hipaaCompliant`** _(boolean)_: The `hipaaCompliant` value.

- **`roomConfigurations`** _(Map<string, RoomConfiguration>)_: Room configurations saved on the project, by name.

To learn more, see [RoomConfiguration](https://docs.livekit.io/reference/other/roomservice-api.md#roomconfiguration).
