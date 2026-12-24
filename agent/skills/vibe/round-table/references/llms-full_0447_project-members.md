
## Project members

## Overview

A project member is a user with a [role](https://docs.livekit.io/reference/api.md#roles) on a project. The role controls what they can do on that project. To add someone to a project, send them an invite. To learn more, see [Project invites](https://docs.livekit.io/reference/api/projects/invites.md).

Listing and getting members need the Read role on the project. Updating and removing members need the Admin role.

To call these endpoints from the CLI, use the `lk project member` commands, for example `lk project member list`.

### Member removal and API keys

Removing a member also revokes the personal [API keys](https://docs.livekit.io/reference/api/projects/keys.md) they own. Service account and agent keys stay.

Removing a member who owns keys needs your confirmation:

1. [Remove the member](#remove-member) with `confirmedNumKeys` set to `0`.
2. If the member owns keys, the request returns `400` and removes no one. Its `MemberRemovalNotConfirmed` detail in the error response gives the number of keys in `numKeys`.
3. Send the request again with `confirmedNumKeys` set to that number.

The API also refuses a member removal that leaves a project with no API key. The detail lists the affected projects in `lastKeyProjectNames`. Generate another key in each of those projects first, such as a service account key.

## The project member object

A user's membership on a project.

- **`projectId`** _(string)_: The project the membership is on (`p_...`).

- **`userId`** _(string)_: The user who holds the membership.

- **`email`** _(string)_: The email address on the user account.

- **`role`** _(int32)_: The role of the user: `0` invited, `1` read, `2` write, `3` admin.

**The project member object**

```json
{
  "projectId": string,
  "userId": string,
  "email": string,
  "role": int32
}

```

## List members

`GET /v0/projects/{projectId}/members`

Lists the project members, ordered by user ID.

Returns a list of [ProjectMember](#the-project-member-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/members" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "projectId": "p_f9779j5lpvh",
      "userId": "Dq7vXm3nKpR2sTwY5bZc4H",
      "email": "kai@example.com",
      "role": 2
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Get member

`GET /v0/projects/{projectId}/members/{userId}`

Returns the membership of one user on a project, with the role of the user. A user who is not a member of the project returns `NotFound`.

Returns the [ProjectMember](#the-project-member-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`userId`** _(string)_: The ID of the user.

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/members/${USER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "member": {
    "projectId": "p_f9779j5lpvh",
    "userId": "Dq7vXm3nKpR2sTwY5bZc4H",
    "email": "kai@example.com",
    "role": 2
  }
}

```

## Update member

`PATCH /v0/projects/{projectId}/members/{userId}`

Changes the role of a member of a project. When `isPrivate` is `false` on the project, the role is the workspace role of the user: the API changes it on the workspace and on every project in the workspace where `isPrivate` is `false`. When `isPrivate` is `true`, only this project changes, and the API sends an email to the member about the new role. A user who is not a member returns `NotFound`. On a plan that allows only the admin role (`3`), the roles `1` and `2` return `FailedPrecondition`. A change that leaves the project without an admin returns `FailedPrecondition`. A caller cannot change their own role: that returns `PermissionDenied`.

Returns the [ProjectMember](#the-project-member-object) object.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`userId`** _(string)_: The ID of the user.

**Request body**

- **`role`** _(int32)_ (optional): Access level to set: 1 read, 2 write, 3 admin.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/members/${USER_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role": 2
  }'

```

**Response**

```json
{
  "member": {
    "projectId": "p_f9779j5lpvh",
    "userId": "Dq7vXm3nKpR2sTwY5bZc4H",
    "email": "kai@example.com",
    "role": 2
  }
}

```

## Remove member

`DELETE /v0/projects/{projectId}/members/{userId}`

Removes a user from a project, and deletes the API keys that the user owns in the project. Agent keys stay. When `isPrivate` is `false` on the project, the API removes the user from the workspace and from every project in it, and deletes the keys that the user owns in all of those projects. When `isPrivate` is `true`, the API sends an email to the user about the removal. Send `confirmedNumKeys` to confirm the number of keys to delete. A removal that deletes the last API key of a project, or that leaves a project without an admin, returns `FailedPrecondition` and changes nothing. A user who is not a member returns `NotFound`. The response has the number of keys that the removal deleted.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`userId`** _(string)_: The ID of the user.

**Query parameters**

- **`confirmedNumKeys`** _(integer)_ (optional): The number of the member's API keys that you agree to delete. Send `0` first. When the member owns API keys, the call fails with `FailedPrecondition` and a `MemberRemovalNotConfirmed` detail. Show its `numKeys` to the user, then send the request again with that number.

**Response fields**

- **`numKeys`** _(integer)_: The number of API keys that the removal deleted, not counting agent keys.

**Request**

```shell
curl -X DELETE "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/members/${USER_ID}" \
  -G \
  --data-urlencode "confirmedNumKeys=1" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "numKeys": 1
}

```
