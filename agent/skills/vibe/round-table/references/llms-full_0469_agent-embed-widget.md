
## Agent embed widget

## Overview

The Agent Embed Widget lets the visitors of a website talk to an agent on LiveKit Cloud. For how the widget works, see [Agent Embed Widget](https://docs.livekit.io/agents/start/embed.md).

The settings control where the widget loads and how it looks. They also control whether visitors can send text messages, share their camera, or share their screen. When the widget is on, anyone who visits an allowed origin can talk to the agent without signing in.

To install the widget, paste the `snippet` value from the response into your page.

Getting the settings needs the Read role on the project. Changing them needs the Write role.

## The agent embed object

The web widget settings of an agent. The widget is a voice assistant that a website shows to its visitors.

- **`agentId`** _(string)_: The ID of the agent on LiveKit Cloud (`CA_...`).

- **`enabled`** _(boolean)_: When `true`, the widget loads on the allowed origins.

- **`allowedOrigins`** _(Array<string>)_: The origins where the widget can load, such as `https://example.com` or `https://*.example.com`. A wildcard matches one subdomain label. `http://localhost` and `http://127.0.0.1` match any port.

- **`agentName`** _(string)_: The agent name that each widget session dispatches. The API sets it on each update. When empty, a session dispatches no agent by name.

- **`theme`** _(EmbedTheme)_: The color theme of the widget.

To learn more, see [EmbedTheme](#embed-theme).

- **`color`** _(string)_: The accent color of the widget, as a hex color such as `#002cf2`. When empty, the widget uses its default color.

- **`logoUrl`** _(string)_: The URL of a logo image that the widget shows. When empty, the widget shows no logo.

- **`chatEnabled`** _(boolean)_: When `true`, a visitor can send text messages to the agent.

- **`cameraEnabled`** _(boolean)_: When `true`, a visitor can share their camera with the agent.

- **`screenShareEnabled`** _(boolean)_: When `true`, a visitor can share their screen with the agent.

- **`snippet`** _(string)_: The script tag to paste into a page. Set only when `enabled` is `true` and `allowedOrigins` is not empty.

- **`updatedAt`** _(timestamp)_: When the settings last changed. Unset when the agent has no saved settings.

**The agent embed object**

```json
{
  "agentId": string,
  "enabled": boolean,
  "allowedOrigins": Array<string>,
  "agentName": string,
  "theme": EmbedTheme,
  "color": string,
  "logoUrl": string,
  "chatEnabled": boolean,
  "cameraEnabled": boolean,
  "screenShareEnabled": boolean,
  "snippet": string,
  "updatedAt": timestamp
}

```

## Get agent embed

`GET /v0/projects/{projectId}/agents/{agentId}/embed`

Returns the web widget settings of an agent, with the script tag to paste into a page. An agent with no saved settings returns the defaults, with `enabled` `false`. An agent that is not in the project returns `NotFound`.

Returns the [AgentEmbed](#the-agent-embed-object) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent on LiveKit Cloud (`CA_...`).

**Request**

```shell
curl -X GET "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/embed" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN"

```

**Response**

```json
{
  "embed": {
    "agentId": "CA_Rk7mQx2VbN4s",
    "enabled": true,
    "allowedOrigins": [
      "https://example.com",
      "https://*.example.com"
    ],
    "agentName": "support-agent",
    "theme": "EMBED_THEME_SYSTEM",
    "color": "#002cf2",
    "logoUrl": "https://example.com/logo.png",
    "chatEnabled": true,
    "cameraEnabled": false,
    "screenShareEnabled": false,
    "snippet": "<script\n  src=\"https://cloud.livekit.io/embed-popup.js\"\n  data-lk-agent=\"CA_Rk7mQx2VbN4s\"\n></script>",
    "updatedAt": "2026-01-15T09:12:40Z"
  }
}

```

## Update agent embed

`PATCH /v0/projects/{projectId}/agents/{agentId}/embed`

Changes the web widget settings of an agent. A field that you do not set keeps its value. When `enabled` is `true`, any visitor of an allowed origin can talk to the agent, with no credentials, and the sessions count toward the usage of the project. To stop the widget, set `enabled` to `false`. Deleting the agent does not delete its settings.

The API sets `agentName` on each update: the name of an Agent Builder agent, or the name that the agent registered under. When LiveKit does not know that name yet, `agentName` keeps its value.

`enabled` `true` with no allowed origins fails with `InvalidArgument`. So do a new origin, a color or a logo URL that is not valid, and camera or screen share on an Agent Builder agent. An origin that the settings hold already is not checked again. A new origin that is not valid gets a `google.rpc.BadRequest` detail with a field violation that names it, such as `allowedOrigins[1]`. An agent that is not in the project returns `NotFound`. An update that conflicts with another update of the agent at the same moment returns `Aborted`: send it again.

Returns the [AgentEmbed](#the-agent-embed-object) object.

**Path parameters**

- **`projectId`** _(string)_: The `projectId` path parameter.

- **`agentId`** _(string)_: The ID of the agent on LiveKit Cloud (`CA_...`).

**Request body**

- **`enabled`** _(boolean)_ (optional): When `true`, the widget loads on the allowed origins. When unset, it does not change.

- **`allowedOrigins`** _(Array<string>)_ (optional): The origins where the widget can load. A list replaces the whole list. When empty, the list does not change. Each origin is `http://` or `https://`, a host and an optional port, with no path or query, such as `https://example.com:8443`. A wildcard is allowed only as the first label, over a domain that is not a public suffix, such as `https://*.example.com` but not `https://*.co.uk`. The API stores each origin as a browser sends it: with no spaces or trailing slash, in lowercase, with an international domain name in punycode, and with no port 443 for `https://` or 80 for `http://`. It drops repeated origins. An origin that the settings hold already stays as it is. At most 100 origins.

- **`theme`** _(EmbedTheme)_ (optional): The color theme. `EMBED_THEME_UNSPECIFIED` keeps the theme.

To learn more, see [EmbedTheme](#embed-theme).

- **`color`** _(string)_ (optional): The accent color, as `#` and 3 or 6 hex digits, such as `#002cf2`. An empty string removes the color. When unset, it does not change.

- **`logoUrl`** _(string)_ (optional): The URL of a logo image, `http://` or `https://`. An empty string removes the logo. When unset, it does not change.

- **`chatEnabled`** _(boolean)_ (optional): When `true`, a visitor can send text messages. When unset, it does not change.

- **`cameraEnabled`** _(boolean)_ (optional): When `true`, a visitor can share their camera. Agent Builder agents do not support it. When unset, it does not change.

- **`screenShareEnabled`** _(boolean)_ (optional): When `true`, a visitor can share their screen. Agent Builder agents do not support it. When unset, it does not change.

**Request**

```shell
curl -X PATCH "https://api.livekit.cloud/v0/projects/${PROJECT_ID}/agents/${AGENT_ID}/embed" \
  -H "Authorization: Bearer $LIVEKIT_SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "enabled": true,
    "allowedOrigins": [
      "https://example.com",
      "https://*.example.com"
    ],
    "color": "#002cf2",
    "chatEnabled": true
  }'

```

**Response**

```json
{
  "embed": {
    "agentId": "CA_Rk7mQx2VbN4s",
    "enabled": true,
    "allowedOrigins": [
      "https://example.com",
      "https://*.example.com"
    ],
    "agentName": "support-agent",
    "theme": "EMBED_THEME_SYSTEM",
    "color": "#002cf2",
    "logoUrl": "https://example.com/logo.png",
    "chatEnabled": true,
    "cameraEnabled": false,
    "screenShareEnabled": false,
    "snippet": "<script\n  src=\"https://cloud.livekit.io/embed-popup.js\"\n  data-lk-agent=\"CA_Rk7mQx2VbN4s\"\n></script>",
    "updatedAt": "2026-01-15T09:12:40Z"
  }
}

```

## Types

Types used by these endpoints, alongside [the agent embed object](#the-agent-embed-object).

### EmbedTheme

The color theme of the widget.

This type has these values:

- `EMBED_THEME_UNSPECIFIED`
- `EMBED_THEME_SYSTEM`
- `EMBED_THEME_LIGHT`
- `EMBED_THEME_DARK`
