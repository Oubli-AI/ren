
## Users

## Overview

A user is a LiveKit Cloud account. The `email` field is the email address on the account.

These endpoints don't change other users. To change someone's role, or to remove them, use [Project members](https://docs.livekit.io/reference/api/projects/members.md).

To [list users](#list-users), set `projectId`. You need the Read role on that project.

[Getting a user](#get-user) returns `404` for any user who doesn't share a project with you, even when the ID exists.

To sign out, [revoke your session token](#revoke-session-token). This endpoint accepts only a session token. An access token gets `401`.

To call these endpoints from the CLI, use the `lk user` commands, for example `lk user list`. The `lk cloud whoami` command [gets the current user](#get-current-user).

## The user object

A LiveKit Cloud user.

- **`id`** _(string)_: The user ID, also the `userId` on project and workspace members.

- **`email`** _(string)_: The email address on the account.

- **`createdAt`** _(timestamp)_: When the account was created.

**The user object**

```json
{
  "id": string,
  "email": string,
  "createdAt": timestamp
}

```

## List users

`GET /v0/users`

Lists the members of a project or a workspace, ordered by user ID. The list does not include pending invitees. Set `projectId`, `workspaceId`, or both. When you set neither, the request fails with `InvalidArgument`.

Returns a list of [User](#the-user-object) objects, with a `pageInfo` cursor.

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`projectId`** _(string)_ (optional): The ID of a project (`p_...`). Returns only the members of this project. Set `projectId`, `workspaceId`, or both. When you set both, the project must be in the workspace, and the list has the members of the project.

- **`workspaceId`** _(string)_ (optional): The ID of a workspace (`wo_...`). Returns only the members of this workspace.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/users" \
  -G \
  --data-urlencode "projectId=$PROJECT_ID" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "id": "LIYM4YkVTydCfM4Jm1kXpq",
      "email": "sam@example.com",
      "createdAt": "2025-11-03T09:12:44Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Get user

`GET /v0/users/{userId}`

Returns a user by ID. You can get yourself, or a user who is a member of a workspace or a project that you are a member of. Any other user returns `NotFound`, the same as a user who does not exist.

Returns the [User](#the-user-object) object.

**Path parameters**

- **`userId`** _(string)_: The ID of the user.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/users/${USER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "user": {
    "id": "LIYM4YkVTydCfM4Jm1kXpq",
    "email": "sam@example.com",
    "createdAt": "2025-11-03T09:12:44Z"
  }
}

```

## Get current user

`GET /v0/users/me`

Returns the user that you are signed in as.

Returns the [User](#the-user-object) object.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/users/me" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "user": {
    "id": "LIYM4YkVTydCfM4Jm1kXpq",
    "email": "sam@example.com",
    "createdAt": "2025-11-03T09:12:44Z"
  }
}

```

## Revoke session token

`DELETE /v0/users/me/session-token`

Revokes the session token that you call with, and signs you out. After this call, the token gets `Unauthenticated` on every call, a retry of this call included. Your other session tokens stay valid. Access tokens that `CreateToken` returned stay valid until they expire.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/users/me/session-token" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{}

```

---

### LiveKit SDKs

---

## JavaScript

_Content not available for /reference/client-sdk-js/index.html_
