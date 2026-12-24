
## Sessions

## Overview

A session is the lifetime of one room, from the first participant joining to the last one leaving. These endpoints list the sessions in a project. For one session, they return its participants, its events, and the connection statistics the dashboard shows in its session view.

Listing and reading sessions need the Read role on the project. For a session transcript, logs, traces, metrics, or recording, see [Session observability](https://docs.livekit.io/reference/api/projects/sessions/observability.md), which needs the Admin role.

> ℹ️ **Recent sessions appear in stages**
> 
> A session that just ended takes a few minutes to appear in full. Until its statistics arrive, it returns without `detail` and with no participants, and its status can still read `SESSION_STATUS_ACTIVE`. Retry rather than treating it as missing.

[Listing sessions](#list-project-sessions) returns the last 14 days unless you set a range. The `filter.range.endTime` parameter defaults to now, and `filter.range.startTime` to 14 days before the end, so set either one or both to read further back. The range can be at most 60 days. A longer range returns `400`.

The list leaves out the sessions of agent simulation runs.

To call these endpoints from the CLI, use the `lk analytics session` commands, for example `lk analytics session list`. The `lk analytics session list` command lists the last 14 days by default.

## The session object

A room session, as `ListProjectSessions` returns it. Only the `detail` from `GetSession` has bandwidth and connection time.

- **`sessionId`** _(string)_: The room session ID (`RM_...`).

- **`roomName`** _(string)_: The name of the room the session ran in.

- **`status`** _(SessionStatus)_: The status of the session. It is `ACTIVE` until LiveKit records that the session closed, so a session that stopped reporting can be `ACTIVE` and have an `endedAt`.

To learn more, see [SessionStatus](#session-status).

- **`startedAt`** _(timestamp)_: When the session started.

- **`endedAt`** _(timestamp)_: The time the session ended. Unset while the session is live. For a session that stopped reporting, this is the time of its last report, also when its status is `ACTIVE`.

- **`numParticipants`** _(int32)_: The number of distinct participants, by identity, that connected for more than zero seconds during the session. This is not a live count: a closed session keeps its total.

- **`tags`** _(Array<string>)_: The tags recorded on the session.

- **`hasDetailData`** _(boolean)_: True when the full detail of the session is final. While `false`, LiveKit still finalizes the end time, the participant counts, and the duration. When `true`, the detail RPCs return complete data.

- **`lastActive`** _(timestamp)_: When the session last reported activity.

**The session object**

```json
{
  "sessionId": string,
  "roomName": string,
  "status": SessionStatus,
  "startedAt": timestamp,
  "endedAt": timestamp,
  "numParticipants": int32,
  "tags": Array<string>,
  "hasDetailData": boolean,
  "lastActive": timestamp
}

```

## List project sessions

`GET /v0/projects/{projectId}/sessions`

Lists the room sessions of a project, newest first. When `filter.range.startTime` is unset, the range starts 14 days before its end. A session that started at `filter.range.endTime` is not included.

Returns a list of [Session](#the-session-object) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`filter.range.startTime`** _(string (date-time))_ (optional): The start of the range, included. Unset means a default length before the end, which the RPC that takes the range gives.

- **`filter.range.endTime`** _(string (date-time))_ (optional): The end of the range. Unset means now. The RPC that takes the range says whether the range includes it.

- **`filter.statuses`** _(Array<SessionStatus>)_ (optional): The statuses to match. A session matches when it has one of the statuses. When empty, a session with any status matches.

To learn more, see [SessionStatus](#session-status).

- **`filter.roomName`** _(string)_ (optional): A prefix of the room name. Returns only the sessions whose room name starts with this value. The match is case-sensitive. For example, `demo-` matches `demo-1` and `demo-lobby`.

- **`filter.sessionId`** _(string)_ (optional): The ID of a room session (`RM_...`). Returns only the session with this exact ID.

- **`filter.tags`** _(Array<string>)_ (optional): The tags to match. A session matches when it has one of the tags.

- **`filter.agentId`** _(string)_ (optional): The ID of a cloud agent (`CA_...`). Returns only the sessions that this agent served.

- **`sortOrder`** _(SortOrder)_ (optional): The sort direction of `startedAt`. Sessions sort only on `startedAt`. Defaults to descending (newest first).

To learn more, see [SortOrder](#sort-order).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "sessionId": "RM_u52jUOHjoTIF",
      "roomName": "support-4821",
      "status": "SESSION_STATUS_CLOSED",
      "startedAt": "2026-01-15T01:38:53Z",
      "endedAt": "2026-01-15T01:43:12Z",
      "numParticipants": 2,
      "tags": [],
      "hasDetailData": true,
      "lastActive": "2026-01-15T01:43:12Z"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Get session

`GET /v0/projects/{projectId}/sessions/{sessionId}`

Returns one room session. The response has the `session` that the list returns, and a `detail` with the participants and the metric timelines.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Response fields**

- **`session`** _(Session)_: The `session` value.

To learn more, see [Session](#the-session-object).

- **`detail`** _(SessionDetail)_: The detail of the session. Absent while LiveKit finalizes the detail. See `hasDetailData` on `session`.

To learn more, see [SessionDetail](#session-detail).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "session": {
    "sessionId": "RM_u52jUOHjoTIF",
    "roomName": "support-4821",
    "status": "SESSION_STATUS_CLOSED",
    "startedAt": "2026-01-15T01:38:53Z",
    "endedAt": "2026-01-15T01:43:12Z",
    "numParticipants": 2,
    "tags": [],
    "hasDetailData": true,
    "lastActive": "2026-01-15T01:43:12Z"
  },
  "detail": {
    "sessionId": "RM_u52jUOHjoTIF",
    "roomName": "support-4821",
    "status": "SESSION_STATUS_CLOSED",
    "startedAt": "2026-01-15T01:38:53Z",
    "endedAt": "2026-01-15T01:43:12Z",
    "numParticipants": 2,
    "bandwidthIn": "319879",
    "bandwidthOut": "230152",
    "connectionSeconds": "514",
    "participants": [
      {
        "participantIdentity": "caller-4821",
        "participantName": "Alex Rivera",
        "joinedAt": "2026-01-15T01:38:55Z",
        "leftAt": "2026-01-15T01:43:11Z",
        "publishedSources": {
          "cameraTrack": false,
          "microphoneTrack": true,
          "screenShareTrack": false,
          "screenShareAudio": false
        },
        "location": "United States",
        "region": "US Central A",
        "sessions": [
          {
            "participantSessionId": "PA_LY3m8dJJVq0Q",
            "joinedAt": "2026-01-15T01:38:55Z",
            "leftAt": "2026-01-15T01:43:11Z",
            "durationSeconds": "256",
            "location": "United States",
            "region": "US Central A",
            "connectionType": "UDP",
            "connectionTimeMs": 175,
            "deviceModel": "Mac17,8",
            "os": "mac",
            "browser": "chrome",
            "sdkVersion": "2.15.8"
          }
        ]
      },
      {
        "participantIdentity": "agent-AJ_3kPq8vRtNmXw",
        "participantName": "",
        "joinedAt": "2026-01-15T01:38:54Z",
        "leftAt": "2026-01-15T01:43:12Z",
        "publishedSources": {
          "cameraTrack": false,
          "microphoneTrack": true,
          "screenShareTrack": false,
          "screenShareAudio": false
        },
        "location": "United States",
        "region": "US Central A",
        "sessions": [
          {
            "participantSessionId": "PA_R0MTmk2ZrIxs",
            "joinedAt": "2026-01-15T01:38:54Z",
            "leftAt": "2026-01-15T01:43:12Z",
            "durationSeconds": "258",
            "location": "United States",
            "region": "US Central A",
            "connectionType": "UDP",
            "connectionTimeMs": 243,
            "deviceModel": "",
            "os": "linux",
            "browser": "",
            "sdkVersion": "1.3.2"
          }
        ]
      }
    ],
    "quality": [
      {
        "timestamp": "2026-01-15T01:40:00Z",
        "value": 0.9
      }
    ],
    "publishBps": [
      {
        "timestamp": "2026-01-15T01:40:00Z",
        "value": 34097.2
      }
    ],
    "subscribeBps": [
      {
        "timestamp": "2026-01-15T01:40:00Z",
        "value": 35428.8
      }
    ],
    "publishFps": [
      {
        "timestamp": "2026-01-15T01:40:00Z",
        "value": 0
      }
    ],
    "subscribeFps": [
      {
        "timestamp": "2026-01-15T01:40:00Z",
        "value": 0
      }
    ],
    "tags": [],
    "participantsPage": {
      "nextCursor": "",
      "hasMore": false
    }
  }
}

```

## List session participants

`GET /v0/projects/{projectId}/sessions/{sessionId}/participants`

Lists the participants of a room session, one item for each identity. Defaults to newest join first. Each item has the participant sessions of the participant (`PA_...`), each with the client that it connected from.

Returns a list of [ParticipantInfo](#participant-info) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`sortBy`** _(ParticipantSortField)_ (optional): The field to sort by. Defaults to `joinedAt`.

To learn more, see [ParticipantSortField](#participant-sort-field).

- **`sortOrder`** _(SortOrder)_ (optional): The sort direction of `sortBy`. Defaults to descending (newest first).

To learn more, see [SortOrder](#sort-order).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/participants" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "participantIdentity": "caller-4821",
      "participantName": "Alex Rivera",
      "joinedAt": "2026-01-15T01:38:55Z",
      "leftAt": "2026-01-15T01:43:11Z",
      "publishedSources": {
        "cameraTrack": false,
        "microphoneTrack": true,
        "screenShareTrack": false,
        "screenShareAudio": false
      },
      "location": "United States",
      "region": "US Central A",
      "sessions": [
        {
          "participantSessionId": "PA_LY3m8dJJVq0Q",
          "joinedAt": "2026-01-15T01:38:55Z",
          "leftAt": "2026-01-15T01:43:11Z",
          "durationSeconds": "256",
          "location": "United States",
          "region": "US Central A",
          "connectionType": "UDP",
          "connectionTimeMs": 175,
          "deviceModel": "Mac17,8",
          "os": "mac",
          "browser": "chrome",
          "sdkVersion": "2.15.8"
        }
      ]
    },
    {
      "participantIdentity": "agent-AJ_3kPq8vRtNmXw",
      "participantName": "",
      "joinedAt": "2026-01-15T01:38:54Z",
      "leftAt": "2026-01-15T01:43:12Z",
      "publishedSources": {
        "cameraTrack": false,
        "microphoneTrack": true,
        "screenShareTrack": false,
        "screenShareAudio": false
      },
      "location": "United States",
      "region": "US Central A",
      "sessions": [
        {
          "participantSessionId": "PA_R0MTmk2ZrIxs",
          "joinedAt": "2026-01-15T01:38:54Z",
          "leftAt": "2026-01-15T01:43:12Z",
          "durationSeconds": "258",
          "location": "United States",
          "region": "US Central A",
          "connectionType": "UDP",
          "connectionTimeMs": 243,
          "deviceModel": "",
          "os": "linux",
          "browser": "",
          "sdkVersion": "1.3.2"
        }
      ]
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## List session events

`GET /v0/projects/{projectId}/sessions/{sessionId}/events`

Lists the events of a room session. Defaults to oldest first. The page info has no total.

When `types` is empty, the list has these seven types: `PARTICIPANT_JOINED`, `PARTICIPANT_LEFT`, `PARTICIPANT_ACTIVE`, `PARTICIPANT_RESUMED`, `ROOM_CREATED`, `ROOM_ENDED`, and `API_CALL`. To get other types, such as `TRACK_PUBLISHED`, set `types`. To get the events of one participant session, set `participantSessionId`. When you set `participantSessionId` and `types` is empty, the list has these eleven types: `PARTICIPANT_JOINED`, `PARTICIPANT_LEFT`, `PARTICIPANT_RESUMED`, `PARTICIPANT_ACTIVE`, `TRACK_MUTED`, `TRACK_UNMUTED`, `TRACK_PUBLISHED`, `TRACK_UNPUBLISHED`, `TRACK_SUBSCRIBED`, `TRACK_SUBSCRIBE_REQUESTED`, and `TRACK_SUBSCRIBE_FAILED`.

Each type matches exactly, so `TRACK_PUBLISHED` does not also return `TRACK_PUBLISHED_UPDATE`. The `payload` of an event has only a fixed set of fields. It does not include participant attributes, participant metadata, or the request bodies of API calls. Each event and participant item has the identity of the participant. For a SIP caller, the identity can be a phone number.

LiveKit keeps events for 60 days. This can be shorter than the other data of the session, so an older session can have no events. An `ACTIVE` session lists the events recorded until now.

Errors: an unknown type or a malformed participant session ID returns `InvalidArgument`. An unknown session returns `NotFound`.

Returns a list of [SessionEvent](#session-event) objects, with a `pageInfo` cursor.

**Path parameters**

- **`projectId`** _(string)_: The project ID (`p_...`).

- **`sessionId`** _(string)_: The session ID (`RM_...`).

**Query parameters**

- **`page.cursor`** _(string)_ (optional): The cursor of the page to return: the `nextCursor` of the previous page. When empty, the list starts at the first item.

- **`page.pageSize`** _(int32)_ (optional): The maximum number of items to return. When 0, the list uses its default page size.

- **`types`** _(Array<string>)_ (optional): The event types to return, by name, such as `TRACK_PUBLISHED`. The names are the values of the LiveKit `AnalyticsEventType`. Each name matches exactly. When empty, the list has the default types. See `ListSessionEvents`. An unknown name returns `InvalidArgument`.

- **`participantSessionId`** _(string)_ (optional): The ID of a participant session (`PA_...`), as in `participantSessionId` of a participant session from `ListSessionParticipants`. Returns only the events of this participant session. Room events and API calls have no participant session, so the list does not include them. A value that is not a `PA_` ID returns `InvalidArgument`.

- **`sortOrder`** _(SortOrder)_ (optional): The sort direction of `timestamp`. Defaults to ascending (oldest first).

To learn more, see [SortOrder](#sort-order).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/sessions/${SESSION_ID}/events" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "items": [
    {
      "participantIdentity": "caller-4821",
      "type": "PARTICIPANT_JOINED",
      "timestamp": "2026-01-15T01:38:55Z",
      "payload": {
        "disconnectReason": "UNKNOWN_REASON",
        "participantKind": "STANDARD",
        "reconnectReason": "RR_UNKNOWN"
      },
      "participantSessionId": "PA_LY3m8dJJVq0Q"
    }
  ],
  "pageInfo": {
    "nextCursor": "",
    "hasMore": false
  }
}

```

## Types

Types used by these endpoints, alongside [the session object](#the-session-object).

### DataPoint

A point of a session time series, such as quality, bandwidth, or frame rate.

- **`timestamp`** _(timestamp)_: The start of the sample interval.

- **`value`** _(number)_: The value over that interval.

### ParticipantInfo

A participant identity of a room session.

- **`participantIdentity`** _(string)_: The identity the participant connected with.

- **`participantName`** _(string)_: The display name of the participant.

- **`joinedAt`** _(timestamp)_: The time of the first join across the connections of the identity.

- **`leftAt`** _(timestamp)_: The time of the last leave across the connections of the identity. Unset while no leave is recorded, so a participant of an active session with no `leftAt` can still be connected.

- **`publishedSources`** _(PublishedSources)_: The track sources that the participant published during the session.

To learn more, see [PublishedSources](#published-sources).

- **`location`** _(string)_: The name of the country, for example `United States`. `Unknown` when the country is not known.

- **`region`** _(string)_: The display name of the LiveKit region. `Unknown` when the region is not recognized.

- **`sessions`** _(Array<ParticipantSession>)_: The participant sessions of the participant, oldest join first. There is one for each connection, so each reconnect adds one. The maximum is 50. For a participant with more, this has the oldest 50. Empty when the participant sessions cannot be read. The other fields still return.

To learn more, see [ParticipantSession](#participant-session).

### ParticipantSession

A participant session: the time from one join of a participant to its leave, with the client that it connected from. A participant that reconnects, from the same device or a different one, has more than one.

- **`participantSessionId`** _(string)_: The ID of the participant session (`PA_...`).

- **`joinedAt`** _(timestamp)_: The time the participant session joined.

- **`leftAt`** _(timestamp)_: The time the participant session left. Unset while no leave is recorded.

- **`durationSeconds`** _(int64)_: The number of seconds from `joinedAt` to `leftAt`. While no leave is recorded, the count goes to the end of the room session, or to now when the room session has no end.

- **`location`** _(string)_: The name of the country, for example `United States`. `Unknown` when the country is not known.

- **`region`** _(string)_: The display name of the LiveKit region. `Unknown` when the region is not recognized.

- **`connectionType`** _(string)_: The transport that the client connected over: `UDP`, `TCP`, or `TURN`. Empty when not reported.

- **`connectionTimeMs`** _(int32)_: The time that the client took to connect, in milliseconds.

- **`deviceModel`** _(string)_: The device model of the client, for example `iPhone 15`.

- **`os`** _(string)_: The operating system of the client: `ios`, `android`, `windows`, `mac`, or `linux`. Empty when not reported.

- **`browser`** _(string)_: The browser of the client, for example `chrome`.

- **`sdkVersion`** _(string)_: The version of the LiveKit client SDK, for example `2.6.1`. The name of the SDK is not recorded.

### ParticipantSortField

The field that a participant list sorts by.

This type has these values:

- `PARTICIPANT_SORT_FIELD_UNSPECIFIED`
- `PARTICIPANT_SORT_FIELD_JOINED_AT`
- `PARTICIPANT_SORT_FIELD_LEFT_AT`

### PublishedSources

The track sources that a participant published.

- **`cameraTrack`** _(boolean)_: True when the participant published a camera track.

- **`microphoneTrack`** _(boolean)_: True when the participant published a microphone track.

- **`screenShareTrack`** _(boolean)_: True when the participant published a screen share track.

- **`screenShareAudio`** _(boolean)_: True when the participant published screen share audio.

### SessionDetail

The detail of a room session. It has the fields of `Session`, and also totals, the first page of participants, and a timeline for each metric.

All timelines use the same time buckets, sized from the length of the session. Each timeline has one point for each bucket, with `0` where a bucket has no data.

- **`sessionId`** _(string)_: The room session ID (`RM_...`).

- **`roomName`** _(string)_: The name of the room the session ran in.

- **`status`** _(SessionStatus)_: The session status, as on Session.

To learn more, see [SessionStatus](#session-status).

- **`startedAt`** _(timestamp)_: When the session started.

- **`endedAt`** _(timestamp)_: When the session ended, as on Session.

- **`numParticipants`** _(int32)_: The number of participants. This is the same count as `numParticipants` in `Session`.

- **`bandwidthIn`** _(int64)_: The number of bytes that participants published, for all track types.

- **`bandwidthOut`** _(int64)_: The number of bytes that participants subscribed to, for all track types.

- **`connectionSeconds`** _(int64)_: The total WebRTC connection time in seconds, of standard participants and self-hosted agents. Cloud agents are not included.

- **`participants`** _(Array<ParticipantInfo>)_: The first page of participants, newest join first. The maximum is 50. When `participantsPage.hasMore` is `true`, call `ListSessionParticipants` to get the next page. Set `page.cursor` to `participantsPage.nextCursor`, and leave `sortBy` and `sortOrder` unset, or set them to `joinedAt` and descending.

To learn more, see [ParticipantInfo](#participant-info).

- **`quality`** _(Array<DataPoint>)_: The average connection quality, as a fraction from 0 to 1 of the track score, which goes from 0 to 5.

To learn more, see [DataPoint](#data-point).

- **`publishBps`** _(Array<DataPoint>)_: The published audio and video bitrate, in bits per second.

To learn more, see [DataPoint](#data-point).

- **`subscribeBps`** _(Array<DataPoint>)_: The subscribed audio and video bitrate, in bits per second.

To learn more, see [DataPoint](#data-point).

- **`publishFps`** _(Array<DataPoint>)_: The published video frame rate.

To learn more, see [DataPoint](#data-point).

- **`subscribeFps`** _(Array<DataPoint>)_: The subscribed video frame rate.

To learn more, see [DataPoint](#data-point).

- **`tags`** _(Array<string>)_: The tags of the session, the same as in `Session`.

- **`participantsPage`** _(PageInfo)_: The page info for `participants`. Unset when the first page cannot be read. The other fields still return, and `ListSessionParticipants` lists the participants.

To learn more, see [PageInfo](https://docs.livekit.io/reference/api/projects.md#page-info).

### SessionEvent

An event of a room session, such as a participant that joins or a track that is published.

- **`participantIdentity`** _(string)_: The identity of the participant that the event is about. Empty for a room event, or for an API call that names no participant.

- **`type`** _(string)_: The type of the event, an `AnalyticsEventType` name such as `PARTICIPANT_JOINED`.

- **`timestamp`** _(timestamp)_: When the event was recorded.

- **`payload`** _(object)_: The fields of the event. Each field is present only when the event has it. The payload has only these fields:

- Participant events: `participantKind`, `disconnectReason`, `reconnectReason`, `isMigration`, and `connectionType`.
- Track events: `trackId`, `trackType`, `trackSource`, `mimeType`, and `muted`.
- `ROOM_ENDED`: `reason`.
- `API_CALL`: `service`, `method`, `status`, `twirpErrorCode`, and `durationNs`.

- **`participantSessionId`** _(string)_: The ID of the participant session (`PA_...`) that the event is about. Empty when `participantIdentity` is empty.

### SessionStatus

The lifecycle state of a session.

This type has these values:

- `SESSION_STATUS_UNSPECIFIED`
- `SESSION_STATUS_ACTIVE`
- `SESSION_STATUS_CLOSED`

### SortOrder

The sort direction of a list.

This type has these values:

- `SORT_ORDER_UNSPECIFIED`
- `SORT_ORDER_ASC`
- `SORT_ORDER_DESC`
