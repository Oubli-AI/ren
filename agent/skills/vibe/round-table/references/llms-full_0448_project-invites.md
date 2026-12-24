
## Project invites

## Overview

A project invite offers someone a [role](https://docs.livekit.io/reference/api.md#roles) on a project: Read, Write, or Admin. The role sets what they can do in the project. It can go to any email address, including one with no LiveKit account yet.

The invite includes a token that identifies it when the recipient accepts or declines. Only the invited email address can answer the invite. The role takes effect only when they accept and become a [project member](https://docs.livekit.io/reference/api/projects/members.md).

An invite expires 48 hours after it's sent. An expired invite returns `400`. Inviting the same address again replaces the earlier invite with a new token, role, and expiry. To change only the role, [update the invite](#update-invite).

Listing invites needs the Read role on the project. Sending, updating, and deleting invites need the Admin role.

To call these endpoints from the CLI, use the `lk project invite` commands, for example `lk project invite list`.

## The project invite object

A pending email invite to a project. The recipient answers it with the token the invite carries.

- **`projectId`** _(string)_: The project the invite is to (`p_...`).

- **`email`** _(string)_: The email address the invite was sent to.

- **`role`** _(int32)_: Access level the invitee takes on the project: 0 invited, 1 read, 2 write, 3 admin.

- **`inviteToken`** _(string)_: The token that identifies the invite. The invitee answers with it. Only `GetInvite` returns it, to the invitee who asks with it. `ListInvites` and `UpdateInvite` leave it empty. `InviteMember` returns the token of the invite that it creates.

- **`expiresAt`** _(timestamp)_: When the invite stops working.

**The project invite object**

```json
{
  "projectId": string,
  "email": string,
  "role": int32,
  "inviteToken": string,
  "expiresAt": timestamp
}

```

## List invites

`GET /v0/projects/{projectId}/invites`

Lists the unexpired invites of a project, ordered by email.

Returns a list of [ProjectInvite](#the-project-invite-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/invites" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "projectId": "p_f9779j5lpvh",
      "email": "dev@example.com",
      "role": 2,
      "inviteToken": "wTq4xK2mNb8vRc6y",
      "expiresAt": "2026-01-17T01:30:15Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Invite member

`POST /v0/projects/{projectId}/invites`

Invites a person to a project by email, with a role. The API sends an email with the invite link, and the response has the invite token. The invite expires after 48 hours. When an invite for the email exists, the API replaces its role, token, and expiry, and the earlier link stops working. A retry replaces the invite and sends a new email. On a plan that allows only the admin role (`3`), the roles `1` and `2` return `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Request body**

The request to invite a user to a project by email. When an invite for the email exists, the API refreshes it. The response has the invite token.

- **`email`** _(string)_ (optional): The email address to invite.

- **`role`** _(int32)_ (optional): Access level to grant on the project: 1 read, 2 write, 3 admin.

**Response fields**

- **`projectId`** _(string)_: The `projectId` value.

- **`inviteToken`** _(string)_: The `inviteToken` value.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/invites" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dev@example.com",
    "role": 2
  }'

```

**Response**

```json
{
  "projectId": "p_f9779j5lpvh",
  "inviteToken": "wTq4xK2mNb8vRc6y"
}

```

## Update invite

`PATCH /v0/projects/{projectId}/invites/{email}`

Changes the role of a pending project invite. The token and the expiry do not change, and the API sends no email. An invite that does not exist returns `NotFound`. An expired invite returns `FailedPrecondition`. On a plan that allows only the admin role (`3`), the roles `1` and `2` return `FailedPrecondition`.

Returns the [ProjectInvite](#the-project-invite-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`email`** _(string)_: The email address of the invited person.

**Request body**

- **`role`** _(int32)_ (optional): Access level to set on the invite: 1 read, 2 write, 3 admin.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/invites/${EMAIL}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role": 3
  }'

```

**Response**

```json
{
  "invite": {
    "projectId": "p_f9779j5lpvh",
    "email": "dev@example.com",
    "role": 3,
    "inviteToken": "wTq4xK2mNb8vRc6y",
    "expiresAt": "2026-01-17T01:30:15Z"
  }
}

```

## Delete invite

`DELETE /v0/projects/{projectId}/invites/{email}`

Deletes a pending project invite, so that its link stops working. When the project is in a workspace, the API also deletes the workspace invite for the same email. An invite that does not exist returns `NotFound`. An expired invite returns `FailedPrecondition`.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`email`** _(string)_: The email address of the invited person.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/invites/${EMAIL}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

## Get invite

`GET /v0/project-invites/{inviteToken}`

Returns a project invite that was sent to you, found by its token. Use it to show the invite before you answer it with `AnswerInvitation`. An invite that was sent to a different email address returns `PermissionDenied`. An expired invite returns `FailedPrecondition`. An unknown token returns `NotFound`.

Returns the [ProjectInvite](#the-project-invite-object) object.

**Path parameters**

- **`inviteToken`** _(string)_: The invite token. The link in the invite email carries it as the `t` query parameter, and `InviteMember` returns it.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/project-invites/${INVITE_TOKEN}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "invite": {
    "projectId": "p_f9779j5lpvh",
    "email": "dev@example.com",
    "role": 2,
    "inviteToken": "wTq4xK2mNb8vRc6y",
    "expiresAt": "2026-01-17T01:30:15Z"
  }
}

```

## Answer invitation

`POST /v0/project-invites/{inviteToken}:answer`

Accepts or declines a project invite that was sent to you. When you accept, you become a member of the project with the role of the invite. When the project is in a workspace, you also become a member of the workspace and of every project in it where `isPrivate` is `false`, with the same role. If you are already a member, the role of the invite replaces your role. When you decline, the API deletes the invite. After you answer, the token stops working, so a retry returns `NotFound`. An invite that was sent to a different email address returns `PermissionDenied`. An expired invite returns `FailedPrecondition`.

If `accept` is `true`, returns the [ProjectMember](https://docs.livekit.io/reference/api/projects/members.md#the-project-member-object) object for the new member. If `accept` is `false`, returns an empty object.

**Path parameters**

- **`inviteToken`** _(string)_: The invite token. The link in the invite email carries it as the `t` query parameter, and `InviteMember` returns it.

**Request body**

- **`accept`** _(boolean)_ (optional): True accepts the invite; `false` declines it.

**Request**

```shell
curl -X POST "https://api.livekit.cloud/v0/project-invites/${INVITE_TOKEN}:answer" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "accept": true
  }'

```

**Response**

```json
{
  "member": {
    "projectId": "p_f9779j5lpvh",
    "userId": "Qm5RtWvXb8KpLn3YcZd7Hf",
    "email": "dev@example.com",
    "role": 2
  }
}

```
