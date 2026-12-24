
## Endpoint token generation

## Overview

Build your own token endpoint for production use. Your backend generates access tokens, and your frontend uses an endpoint `TokenSource` to fetch them. If your endpoint follows the standard endpoint format, it works with all LiveKit client SDKs. To make the endpoint secure, add your own authentication. Then [authorize each request](#authorize-requests), so that a user gets only the room, identity, and agents that your app permits.

This is the production alternative to the [development token server](https://docs.livekit.io/frontends/build/authentication/development-token-server.md).

### Endpoint schema

Your endpoint reads these fields from the request body and encodes the relevant attributes into the token. Your endpoint decides which fields a client can set. See [Authorizing requests](#authorize-requests).

#### Request

A `POST` request with a JSON body containing any of these fields:

- **`room_name`** _(string)_ (optional): Room to join. Created on first join if it doesn't exist.

- **`participant_identity`** _(string)_ (optional): Participant identity. Surfaces as `LocalParticipant.identity` on the client. The examples on this page don't use this field. They set the identity from the authenticated user.

- **`participant_name`** _(string)_ (optional): Display name. Surfaces as `LocalParticipant.name` on the client.

- **`room_config`** _(RoomConfiguration)_ (optional): Room-level config including agent dispatch info. See [Tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md). The examples on this page read only the agent to dispatch from this field.

- **`participant_metadata`** _(string)_ (optional): Your app's payload. Surfaces as `participant.metadata` on the client.

- **`participant_attributes`** _(map<string, string>)_ (optional): Your app's payload. Surfaces as `participant.attributes` on the client.

> 💡 **Agent dispatch**
> 
> The client SDKs package agent information (such as `agent_name`, `metadata`, and the optional [`deployment`](https://docs.livekit.io/agents/server/agent-dispatch.md#deployments)) into `room_config` before sending the request. Your endpoint reads the agent fields from `room_config`, checks them, and builds the room configuration for the token. 1:1 agent applications need agent dispatch. For the checks to make, see [Authorizing requests](#authorize-requests).

#### Response

A `201 Created` response with a JSON body containing these fields:

- **`server_url`** _(string)_: Room connection URL.

- **`participant_token`** _(string)_: Room connection token.

### Authorizing requests

LiveKit accepts any token that your endpoint signs. Authentication identifies the user, but it doesn't limit what that user can request. If your endpoint signs the request body without checks, any authenticated user can get a token for any room, with any identity, and with any room configuration.

After you authenticate the user, apply these rules to the fields in the request:

- **Identity**: Set the participant identity from the authenticated user. If your app accepts `participant_identity` from the request, check that the identity belongs to that user.
- **Room**: Check that the user can join the room in `room_name`. If not, return a `403` status code. If the request has no room name, create one on the server.
- **Room configuration**: Validate `room_config`, and copy only the fields that your app allows into a new `RoomConfiguration`. Don't pass `room_config` to the token unchanged. The examples copy only the agent to dispatch.
- **Agent**: Check the agent name against a list of agents that clients can dispatch. For an agent that isn't in the list, return a `400` status code.
- **Deployment**: Check a `deployment` from the client against a list of allowed values. The examples return a `400` status code for a request that sets one, and don't use other agent fields, such as `thread_id`.
- **Agent metadata**: Handle the agent metadata as user input in your agent. The client sets it.
- **Name, metadata, and attributes**: Set `participant_name`, `participant_metadata`, and `participant_attributes` on the server if your app needs trusted values. The examples accept them from the client, so don't use them for roles or permissions.

The examples on this page apply these rules. To use an example, replace these items:

- **The `authenticate` function**: Returns the user for a valid request. See [Adding authentication](#adding-authentication).
- **The `ALLOWED_AGENTS` list**: Holds the names of the agents that your client can dispatch.
- **The `canJoinRoom` function**: Decides which rooms a user can join. The endpoint calls it only when the request has a room name. If your client doesn't send `room_name`, as in most 1:1 agent apps, make this function deny every room. See [Authorizing rooms](#authorizing-rooms).

Some examples use other names for these items, to follow the conventions of the language. For example, the Python examples use `can_join_room`.

## Use an endpoint-based TokenSource

This guide walks you through setting up a server to generate room connection credentials.

### Sending authentication headers

If your token endpoint is protected (for example, with JWT or API key validation), the client must send credentials when requesting a token. Pass custom request options when creating the `TokenSource` so that each token request includes the required headers.

In JavaScript and TypeScript, `TokenSource.endpoint` accepts an optional second argument ([RequestInit](https://developer.mozilla.org/en-US/docs/Web/API/RequestInit)). Use the `headers` property to add an `Authorization` header or other auth headers. Swift, Kotlin, and Flutter also support custom headers on their endpoint `TokenSource`. On the server, your `authenticate` function reads these headers. See [Adding authentication](#adding-authentication).

1. Install the LiveKit Server SDK:

   **Go**:

   ```shell
   go mod init example_server
   go get github.com/livekit/protocol/auth github.com/livekit/protocol/livekit github.com/google/uuid

   ```

   ---

   **Node.js**:

   ```shell
   # yarn:
   yarn add livekit-server-sdk express

   # npm:
   npm install livekit-server-sdk express --save

   ```

   ---

   **Ruby**:

   ```ruby
   # Add to your Gemfile
   gem 'livekit-server-sdk'
   gem 'sinatra'
   gem 'rackup'
   gem 'puma'

   ```

   ---

   **Python**:

   ```shell
   uv add livekit-api fastapi uvicorn

   ```

   ---

   **Rust**:

   ```toml
   # Cargo.toml
   [package]
   name = "example_server"
   version = "0.1.0"
   edition = "2021"

   [dependencies]
   livekit-api = "0.12"
   livekit-protocol = "0.12"
   # Remaining deps are for the example server
   warp = { version = "0.4", features = ["server"] }
   serde = { version = "1.0", features = ["derive"] }
   serde_json = "1.0"
   tokio = { version = "1", features = ["full"] }
   uuid = { version = "1", features = ["v4"] }

   ```

   ---

   **PHP**:

   ```shell
   composer require agence104/livekit-server-sdk

   ```
2. Create a new file named `development.env` with your connection URL, API key, and secret:

   ```shell
   export LIVEKIT_URL=<your LiveKit server URL>
   export LIVEKIT_API_KEY=<YOUR_API_KEY>
   export LIVEKIT_API_SECRET=<YOUR_API_SECRET>

   ```
3. Create a server to host an endpoint at `/getToken`, following the token endpoint specification:

   **Go**:

   ```go
   // server.go
   package main

   import (
     "encoding/json"
     "io"
     "log"
     "net/http"
     "os"
     "slices"

     "github.com/google/uuid"
     "github.com/livekit/protocol/auth"
     "github.com/livekit/protocol/livekit"
   )

   // TODO: Replace with the names of the agents that a client can dispatch.
   var allowedAgents = []string{"my-agent"}

   type User struct {
     ID   string
     Name string
   }

   type TokenSourceRequest struct {
     RoomName              string                     `json:"room_name"`
     ParticipantName       string                     `json:"participant_name"`
     ParticipantMetadata   string                     `json:"participant_metadata"`
     ParticipantAttributes map[string]string          `json:"participant_attributes"`
     RoomConfig            *livekit.RoomConfiguration `json:"room_config"`
   }

   type TokenSourceResponse struct {
     ServerURL        string `json:"server_url"`
     ParticipantToken string `json:"participant_token"`
   }

   // TODO: Before you deploy, replace this with the authentication for your app.
   // Return the user for a valid request, or nil.
   // This placeholder accepts every request as a new user.
   func authenticate(r *http.Request) *User {
     return &User{ID: "quickstart-" + uuid.NewString(), Name: "quickstart-username"}
   }

   // TODO: Before you deploy, replace this with the rule for which
   // rooms a user can join. This placeholder allows every room.
   func canJoinRoom(user *User, roomName string) bool {
     return true
   }

   func writeJSON(w http.ResponseWriter, status int, v any) {
     w.Header().Set("Content-Type", "application/json")
     w.WriteHeader(status)
     json.NewEncoder(w).Encode(v)
   }

   func writeError(w http.ResponseWriter, status int, message string) {
     writeJSON(w, status, map[string]string{"error": message})
   }

   func main() {
     http.HandleFunc("POST /getToken", func(w http.ResponseWriter, r *http.Request) {
       user := authenticate(r)
       if user == nil {
         writeError(w, http.StatusUnauthorized, "Unauthorized")
         return
       }

       var body TokenSourceRequest
       if err := json.NewDecoder(r.Body).Decode(&body); err != nil && err != io.EOF {
         writeError(w, http.StatusBadRequest, "Invalid request body")
         return
       }

       // Check that the user can join the requested room. Without a room name, create a new room.
       roomName := body.RoomName
       if roomName == "" {
         roomName = "room-" + uuid.NewString()
       } else if !canJoinRoom(user, roomName) {
         writeError(w, http.StatusForbidden, "Forbidden")
         return
       }

       at := auth.NewAccessToken(os.Getenv("LIVEKIT_API_KEY"), os.Getenv("LIVEKIT_API_SECRET"))
       at.AddGrant(&auth.VideoGrant{
         RoomJoin: true,
         Room:     roomName,
       })

       // The identity comes from the authenticated user, not from the request.
       at.SetIdentity(user.ID)

       // The client sets these values. Don't use them for roles or permissions.
       if body.ParticipantName != "" {
         at.SetName(body.ParticipantName)
       } else {
         at.SetName(user.Name)
       }
       at.SetMetadata(body.ParticipantMetadata)
       at.SetAttributes(body.ParticipantAttributes)

       // Validate `room_config`. Copy only the fields that your app allows.
       if agents := body.RoomConfig.GetAgents(); len(agents) > 0 {
         agent := agents[0]
         if !slices.Contains(allowedAgents, agent.GetAgentName()) {
           writeError(w, http.StatusBadRequest, "Agent not allowed")
           return
         }
         // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
         if agent.GetDeployment() != "" {
           writeError(w, http.StatusBadRequest, "Deployment not allowed")
           return
         }
         at.SetRoomConfig(&livekit.RoomConfiguration{
           Agents: []*livekit.RoomAgentDispatch{{
             AgentName: agent.GetAgentName(),
             // The client sets the agent metadata. Handle it as user input in your agent.
             Metadata: agent.GetMetadata(),
           }},
         })
       }

       token, err := at.ToJWT()
       if err != nil {
         writeError(w, http.StatusInternalServerError, "Failed to create token")
         return
       }

       writeJSON(w, http.StatusCreated, TokenSourceResponse{
         ServerURL:        os.Getenv("LIVEKIT_URL"),
         ParticipantToken: token,
       })
     })

     log.Fatal(http.ListenAndServe(":3000", nil))
   }

   ```

   ---

   **Node.js**:

   ```js
   // server.js
   import express from 'express';
   import { randomUUID } from 'node:crypto';
   import { AccessToken, RoomAgentDispatch, RoomConfiguration } from 'livekit-server-sdk';

   const app = express();
   const port = 3000;

   app.use(express.json());

   // TODO: Replace with the names of the agents that a client can dispatch.
   const ALLOWED_AGENTS = ['my-agent'];

   // TODO: Before you deploy, replace this with the authentication for your app.
   // Return the user for a valid request, or null.
   // This placeholder accepts every request as a new user.
   async function authenticate(req) {
     return { id: `quickstart-${randomUUID()}`, name: 'quickstart-username' };
   }

   // TODO: Before you deploy, replace this with the rule for which
   // rooms a user can join. This placeholder allows every room.
   async function canJoinRoom(user, roomName) {
     return true;
   }

   app.post('/getToken', async (req, res) => {
     const user = await authenticate(req);
     if (!user) {
       return res.status(401).send({ error: 'Unauthorized' });
     }

     const body = req.body ?? {};

     // Check that the user can join the requested room. Without a room name, create a new room.
     const requestedRoom = typeof body.room_name === 'string' ? body.room_name : '';
     if (requestedRoom && !(await canJoinRoom(user, requestedRoom))) {
       return res.status(403).send({ error: 'Forbidden' });
     }
     const roomName = requestedRoom || `room-${randomUUID()}`;

     const at = new AccessToken(process.env.LIVEKIT_API_KEY, process.env.LIVEKIT_API_SECRET, {
       // The identity comes from the authenticated user, not from the request.
       identity: String(user.id),

       // The client sets these values. Don't use them for roles or permissions.
       name: body.participant_name ?? user.name,
       metadata: body.participant_metadata ?? '',
       attributes: body.participant_attributes ?? {},

       // Token to expire after 10 minutes
       ttl: '10m',
     });
     at.addGrant({ roomJoin: true, room: roomName });

     // Validate `room_config`. Copy only the fields that your app allows.
     const agent = body.room_config?.agents?.[0];
     if (agent) {
       if (!ALLOWED_AGENTS.includes(agent.agent_name)) {
         return res.status(400).send({ error: 'Agent not allowed' });
       }
       // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
       if (agent.deployment) {
         return res.status(400).send({ error: 'Deployment not allowed' });
       }
       at.roomConfig = new RoomConfiguration({
         agents: [
           new RoomAgentDispatch({
             agentName: agent.agent_name,
             // The client sets the agent metadata. Handle it as user input in your agent.
             metadata: String(agent.metadata ?? ''),
           }),
         ],
       });
     }

     const participantToken = await at.toJwt();

     res.status(201).send({ server_url: process.env.LIVEKIT_URL, participant_token: participantToken });
   });

   app.listen(port, () => {
     console.log(`Server listening on port ${port}`);
   });

   ```

   ---

   **Ruby**:

   ```ruby
   # server.rb
   require 'livekit'
   require 'sinatra'
   require 'json'
   require 'securerandom'

   set :port, 3000

   # TODO: Replace with the names of the agents that a client can dispatch.
   ALLOWED_AGENTS = ['my-agent'].freeze

   User = Struct.new(:id, :name)

   # TODO: Before you deploy, replace this with the authentication for your app.
   # Return the user for a valid request, or nil.
   # This placeholder accepts every request as a new user.
   def authenticate(request)
     User.new("quickstart-#{SecureRandom.uuid}", 'quickstart-username')
   end

   # TODO: Before you deploy, replace this with the rule for which
   # rooms a user can join. This placeholder allows every room.
   def can_join_room?(user, room_name)
     true
   end

   def create_token(user, room_name, body)
     token = LiveKit::AccessToken.new(api_key: ENV['LIVEKIT_API_KEY'], api_secret: ENV['LIVEKIT_API_SECRET'])
     token.video_grant = LiveKit::VideoGrant.new(roomJoin: true, room: room_name)

     # The identity comes from the authenticated user, not from the request.
     token.identity = user.id.to_s

     # The client sets these values. Don't use them for roles or permissions.
     token.name = body['participant_name'] || user.name
     token.metadata = body['participant_metadata'] if body['participant_metadata']
     token.attributes = body['participant_attributes'] if body['participant_attributes']

     # Validate `room_config`. Copy only the fields that your app allows.
     agent = body.dig('room_config', 'agents', 0)
     if agent
       halt 400, JSON.generate(error: 'Agent not allowed') unless ALLOWED_AGENTS.include?(agent['agent_name'])
       # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
       halt 400, JSON.generate(error: 'Deployment not allowed') unless agent['deployment'].to_s.empty?
       token.room_config = LiveKit::Proto::RoomConfiguration.new(
         agents: [
           LiveKit::Proto::RoomAgentDispatch.new(
             agent_name: agent['agent_name'],
             # The client sets the agent metadata. Handle it as user input in your agent.
             metadata: agent['metadata'].to_s
           )
         ]
       )
     end

     token.to_jwt
   end

   post '/getToken' do
     content_type :json

     user = authenticate(request)
     halt 401, JSON.generate(error: 'Unauthorized') unless user

     body_text = request.body.read
     body = body_text.empty? ? {} : JSON.parse(body_text)
     body = {} unless body.is_a?(Hash)

     # Check that the user can join the requested room. Without a room name, create a new room.
     requested_room = body['room_name'].is_a?(String) ? body['room_name'] : ''
     if !requested_room.empty? && !can_join_room?(user, requested_room)
       halt 403, JSON.generate(error: 'Forbidden')
     end
     room_name = requested_room.empty? ? "room-#{SecureRandom.uuid}" : requested_room

     status 201
     JSON.generate(server_url: ENV['LIVEKIT_URL'], participant_token: create_token(user, room_name, body))
   end

   ```

   ---

   **Python**:

   ```python
   # server.py
   import os
   import uuid
   from typing import Dict, Optional

   from fastapi import Depends, FastAPI, Header, HTTPException
   from google.protobuf import json_format
   from livekit import api
   from pydantic import BaseModel
   import uvicorn

   app = FastAPI()

   # TODO: Replace with the names of the agents that a client can dispatch.
   ALLOWED_AGENTS = ['my-agent']


   # The endpoint doesn't read `participant_identity`.
   class TokenRequest(BaseModel):
       room_name: Optional[str] = None
       participant_name: Optional[str] = None
       participant_metadata: Optional[str] = None
       participant_attributes: Optional[Dict[str, str]] = None
       room_config: Optional[dict] = None


   class User(BaseModel):
       id: str
       name: str


   # TODO: Before you deploy, replace this with the authentication for your app.
   # Return the user for a valid request, or raise a 401 error.
   # This placeholder accepts every request as a new user.
   async def authenticate(authorization: str = Header(default='')) -> User:
       return User(id=f'quickstart-{uuid.uuid4()}', name='quickstart-username')


   # TODO: Before you deploy, replace this with the rule for which
   # rooms a user can join. This placeholder allows every room.
   async def can_join_room(user: User, room_name: str) -> bool:
       return True


   @app.post('/getToken', status_code=201)
   async def get_token(request: TokenRequest, user: User = Depends(authenticate)):
       # Check that the user can join the requested room. Without a room name, create a new room.
       if request.room_name and not await can_join_room(user, request.room_name):
           raise HTTPException(status_code=403, detail='Forbidden')
       room_name = request.room_name or f'room-{uuid.uuid4()}'

       # The identity comes from the authenticated user, not from the request.
       token = (
           api.AccessToken(os.environ['LIVEKIT_API_KEY'], os.environ['LIVEKIT_API_SECRET'])
           .with_identity(user.id)
           .with_grants(api.VideoGrants(room_join=True, room=room_name))
       )

       # The client sets these values. Don't use them for roles or permissions.
       token = token.with_name(request.participant_name or user.name)
       if request.participant_metadata:
           token = token.with_metadata(request.participant_metadata)
       if request.participant_attributes:
           token = token.with_attributes(request.participant_attributes)

       # Validate `room_config`. Copy only the fields that your app allows.
       try:
           room_config = json_format.ParseDict(
               request.room_config or {}, api.RoomConfiguration(), ignore_unknown_fields=True
           )
       except json_format.ParseError:
           raise HTTPException(status_code=400, detail='Invalid room configuration')
       if room_config.agents:
           agent = room_config.agents[0]
           if agent.agent_name not in ALLOWED_AGENTS:
               raise HTTPException(status_code=400, detail='Agent not allowed')
           # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
           if agent.deployment:
               raise HTTPException(status_code=400, detail='Deployment not allowed')
           # The client sets the agent metadata. Handle it as user input in your agent.
           dispatch = api.RoomAgentDispatch(agent_name=agent.agent_name, metadata=agent.metadata)
           token = token.with_room_config(api.RoomConfiguration(agents=[dispatch]))

       return {
           'server_url': os.environ['LIVEKIT_URL'],
           'participant_token': token.to_jwt(),
       }


   if __name__ == '__main__':
       uvicorn.run(app, port=3000)

   ```

   ---

   **Rust**:

   ```rust
   // src/main.rs

   use livekit_api::access_token;
   use livekit_protocol::{RoomAgentDispatch, RoomConfiguration};
   use serde::{Deserialize, Serialize};
   use serde_json::json;
   use std::collections::HashMap;
   use std::env;
   use uuid::Uuid;
   use warp::http::{HeaderMap, StatusCode};
   use warp::hyper::body::Bytes;
   use warp::Filter;

   // TODO: Replace with the names of the agents that a client can dispatch.
   const ALLOWED_AGENTS: [&str; 1] = ["my-agent"];

   struct User {
       id: String,
       name: String,
   }

   #[derive(Deserialize, Default)]
   struct TokenSourceRequest {
       #[serde(default)]
       room_name: Option<String>,
       #[serde(default)]
       participant_name: Option<String>,
       #[serde(default)]
       participant_metadata: Option<String>,
       #[serde(default)]
       participant_attributes: HashMap<String, String>,
       #[serde(default)]
       room_config: Option<RoomConfiguration>,
   }

   #[derive(Serialize)]
   struct TokenSourceResponse {
       server_url: String,
       participant_token: String,
   }

   // TODO: Before you deploy, replace this with the authentication for your app.
   // Return the user for a valid request, or None.
   // This placeholder accepts every request as a new user.
   async fn authenticate(_headers: &HeaderMap) -> Option<User> {
       Some(User {
           id: format!("quickstart-{}", Uuid::new_v4()),
           name: "quickstart-username".to_string(),
       })
   }

   // TODO: Before you deploy, replace this with the rule for which
   // rooms a user can join. This placeholder allows every room.
   async fn can_join_room(_user: &User, _room_name: &str) -> bool {
       true
   }

   #[tokio::main]
   async fn main() {
       let server_url = env::var("LIVEKIT_URL").expect("LIVEKIT_URL is not set");

       // Define the route
       let create_token_route = warp::path("getToken")
           .and(warp::post())
           .and(warp::header::headers_cloned())
           .and(warp::body::bytes())
           .then(move |headers: HeaderMap, body: Bytes| {
               let server_url = server_url.clone();
               async move {
                   match create_token(headers, body).await {
                       Ok(participant_token) => warp::reply::with_status(
                           warp::reply::json(&TokenSourceResponse {
                               server_url,
                               participant_token,
                           }),
                           StatusCode::CREATED,
                       ),
                       Err((status, error)) => warp::reply::with_status(
                           warp::reply::json(&json!({ "error": error })),
                           status,
                       ),
                   }
               }
           });

       // Start the server
       warp::serve(create_token_route)
           .run(([127, 0, 0, 1], 3000))
           .await;
   }

   // Token creation function
   async fn create_token(
       headers: HeaderMap,
       body: Bytes,
   ) -> Result<String, (StatusCode, &'static str)> {
       let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
       let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

       let user = authenticate(&headers)
           .await
           .ok_or((StatusCode::UNAUTHORIZED, "Unauthorized"))?;

       let body: TokenSourceRequest = if body.is_empty() {
           TokenSourceRequest::default()
       } else {
           serde_json::from_slice(&body)
               .map_err(|_| (StatusCode::BAD_REQUEST, "Invalid request body"))?
       };

       // Check that the user can join the requested room. Without a room name, create a new room.
       let room_name = match body.room_name.filter(|room_name| !room_name.is_empty()) {
           Some(room_name) if can_join_room(&user, &room_name).await => room_name,
           Some(_) => return Err((StatusCode::FORBIDDEN, "Forbidden")),
           None => format!("room-{}", Uuid::new_v4()),
       };

       let mut token = access_token::AccessToken::with_api_key(&api_key, &api_secret)
           .with_grants(access_token::VideoGrants {
               room_join: true,
               room: room_name,
               ..Default::default()
           })
           // The identity comes from the authenticated user, not from the request.
           .with_identity(&user.id)
           // The client sets these values. Don't use them for roles or permissions.
           .with_name(body.participant_name.as_deref().unwrap_or(&user.name))
           .with_metadata(body.participant_metadata.as_deref().unwrap_or_default())
           .with_attributes(body.participant_attributes);

       // Validate `room_config`. Copy only the fields that your app allows.
       if let Some(agent) = body
           .room_config
           .and_then(|config| config.agents.into_iter().next())
       {
           if !ALLOWED_AGENTS.contains(&agent.agent_name.as_str()) {
               return Err((StatusCode::BAD_REQUEST, "Agent not allowed"));
           }
           // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
           if !agent.deployment.is_empty() {
               return Err((StatusCode::BAD_REQUEST, "Deployment not allowed"));
           }
           token = token.with_room_config(RoomConfiguration {
               agents: vec![RoomAgentDispatch {
                   agent_name: agent.agent_name,
                   // The client sets the agent metadata. Handle it as user input in your agent.
                   metadata: agent.metadata,
                   ..Default::default()
               }],
               ..Default::default()
           });
       }

       token
           .to_jwt()
           .map_err(|_| (StatusCode::INTERNAL_SERVER_ERROR, "Could not create token"))
   }

   ```

   ---

   **PHP**:

   ```php
   <?php
   // server.php
   // Note: This example assumes the server is accessible on port 3000 to match the client SDK examples.
   // If using Apache/Nginx (typically ports 80/8080), configure your web server to proxy requests
   // to port 3000, or update the client SDK examples to use your server's port.

   require __DIR__ . '/vendor/autoload.php';

   use Agence104\LiveKit\AccessToken;
   use Agence104\LiveKit\AccessTokenOptions;
   use Agence104\LiveKit\RoomAgentDispatch;
   use Agence104\LiveKit\RoomConfiguration;
   use Agence104\LiveKit\VideoGrant;

   // TODO: Replace with the names of the agents that a client can dispatch.
   const ALLOWED_AGENTS = ['my-agent'];

   // TODO: Before you deploy, replace this with the authentication for your app.
   // Return the user for a valid request, or null.
   // This placeholder accepts every request as a new user.
   function authenticate(): ?array {
     return ['id' => 'quickstart-' . randomUuid(), 'name' => 'quickstart-username'];
   }

   // TODO: Before you deploy, replace this with the rule for which
   // rooms a user can join. This placeholder allows every room.
   function canJoinRoom(array $user, string $roomName): bool {
     return true;
   }

   function randomUuid(): string {
     $bytes = random_bytes(16);
     $bytes[6] = chr(ord($bytes[6]) & 0x0f | 0x40);
     $bytes[8] = chr(ord($bytes[8]) & 0x3f | 0x80);
     return vsprintf('%s%s-%s-%s-%s-%s%s%s', str_split(bin2hex($bytes), 4));
   }

   function respond(int $status, array $data): never {
     http_response_code($status);
     header('Content-Type: application/json');
     echo json_encode($data);
     exit;
   }

   $user = authenticate();
   if (!$user) {
     respond(401, ['error' => 'Unauthorized']);
   }

   // Get the incoming JSON request body
   $body = json_decode(file_get_contents('php://input'), true);

   // Validate that we have a JSON object
   if (!is_array($body)) {
     respond(400, ['error' => 'Invalid JSON in request body']);
   }

   // Check that the user can join the requested room. Without a room name, create a new room.
   $requestedRoom = is_string($body['room_name'] ?? null) ? $body['room_name'] : '';
   if ($requestedRoom !== '' && !canJoinRoom($user, $requestedRoom)) {
     respond(403, ['error' => 'Forbidden']);
   }
   $roomName = $requestedRoom !== '' ? $requestedRoom : 'room-' . randomUuid();

   // Define the token options.
   $tokenOptions = (new AccessTokenOptions())
     // The identity comes from the authenticated user, not from the request.
     ->setIdentity((string) $user['id'])
     // The client sets these values. Don't use them for roles or permissions.
     ->setName(is_string($body['participant_name'] ?? null) ? $body['participant_name'] : $user['name'])
     ->setMetadata(is_string($body['participant_metadata'] ?? null) ? $body['participant_metadata'] : null)
     ->setAttributes(is_array($body['participant_attributes'] ?? null) ? $body['participant_attributes'] : null);

   // Validate `room_config`. Copy only the fields that your app allows.
   $agent = $body['room_config']['agents'][0] ?? null;
   if ($agent) {
     if (!in_array($agent['agent_name'] ?? null, ALLOWED_AGENTS, true)) {
       respond(400, ['error' => 'Agent not allowed']);
     }
     // Version 1.3.5 of this SDK can't set a deployment.
     if (!empty($agent['deployment'])) {
       respond(400, ['error' => 'Deployment not allowed']);
     }
     $tokenOptions->setRoomConfig((new RoomConfiguration())->setAgents([
       (new RoomAgentDispatch())
         ->setAgentName($agent['agent_name'])
         // The client sets the agent metadata. Handle it as user input in your agent.
         ->setMetadata(is_scalar($agent['metadata'] ?? null) ? (string) $agent['metadata'] : ''),
     ]));
   }

   // Define the video grants.
   $videoGrant = (new VideoGrant())
     ->setRoomJoin()
     // If this room doesn't exist, it'll be automatically created when
     // the first participant joins
     ->setRoomName($roomName);

   $token = (new AccessToken(getenv('LIVEKIT_API_KEY'), getenv('LIVEKIT_API_SECRET')))
     ->init($tokenOptions)
     ->setGrant($videoGrant);

   respond(201, [
     'server_url' => getenv('LIVEKIT_URL'),
     'participant_token' => $token->toJwt(),
   ]);

   ```

   > 🔥 **Replace the placeholders before you deploy**
   > 
   > In these examples, the `authenticate` placeholder accepts every request and the `canJoinRoom` placeholder allows every room, so that you can test locally. Replace both before you deploy. See [Authorizing requests](#authorize-requests).
4. Load the environment variables and run the server:

   **Go**:

   ```shell
   $ source development.env
   $ go run server.go

   ```

   ---

   **Node.js**:

   ```shell
   $ source development.env
   $ node server.js

   ```

   ---

   **Ruby**:

   ```shell
   $ source development.env
   $ ruby server.rb

   ```

   ---

   **Python**:

   ```shell
   $ source development.env
   $ python server.py

   ```

   ---

   **Rust**:

   ```shell
   $ source development.env
   $ cargo r src/main.rs

   ```

   ---

   **PHP**:

   ```shell
   $ source development.env
   $ php -S localhost:3000 server.php

   ```

   > ℹ️ **Custom token permissions**
   > 
   > See the [Tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md) page for more information on how to generate tokens with custom permissions.
5. Consume your endpoint with a `TokenSource`:

   **JavaScript**:

   ```typescript
   import { Room, TokenSource } from 'livekit-client';

   // Create the TokenSource. Pass a second argument to send custom headers (e.g. for endpoint auth).
   const tokenSource = TokenSource.endpoint("http://localhost:3000/getToken", {
     // TODO: Add your authentication here
     // headers: {
     //   Authorization: `Bearer ${getUserAuthToken()}`,
     // },
   });

   // Generate a new token
   const { serverUrl, participantToken } = await tokenSource.fetch({ roomName: "room name to join" });

   // Use the generated token to connect to a room
   const room = new Room();
   room.connect(serverUrl, participantToken);

   ```

   ---

   **React**:

   ```typescript
   import { useEffect } from 'react';
   import { Track, TokenSource } from 'livekit-client';
   import { useSession, SessionProvider, useTracks, VideoTrack } from '@livekit/components-react';

   // Create the TokenSource with auth headers so your protected endpoint can validate the request.
   const tokenSource = TokenSource.endpoint("http://localhost:3000/getToken", {
     // TODO: Add your authentication here
     // headers: {
     //   Authorization: `Bearer ${getUserAuthToken()}`,
     // },
   });

   export const MyPage = () => {
     const session = useSession(tokenSource, { roomName: "room name to join" });

     // Start the session when the component mounts, and end the session when the component unmounts
     useEffect(() => {
       session.start();
       return () => {
         session.end();
       };
     }, []);

     return (
       <SessionProvider session={session}>
         <MyComponent />
       </SessionProvider>
     )
   }

   export const MyComponent = () => {
     // Access the session available via the context to build your app
     // ie, show a list of all camera tracks:
     const cameraTracks = useTracks([Track.Source.Camera], {onlySubscribed: true});
     return (
       <>
         {cameraTracks.map((trackReference) => {
           return (
             <VideoTrack key={trackReference.publication.trackSid} trackRef={trackReference} />
           )
         })}
       </>
     )
   }

   ```

   ---

   **Swift**:

   ```swift
   import LiveKitComponents

   struct MyEndpointTokenSource: EndpointTokenSource {
       let url: URL
       let headers: [String: String]
   }

   @main
   struct SessionApp: App {
       let session: Session

       init() {
           let tokenSource = MyEndpointTokenSource(
               url: URL(string: "http://localhost:3000/getToken")!,
               headers: ["Authorization": "Bearer \(getUserAuthToken())"]  // your app's auth token
           ).cached()
           session = Session(tokenSource: tokenSource, tokenOptions: TokenRequestOptions())
       }

       var body: some Scene {
           WindowGroup {
               ContentView()
                   .environmentObject(session)
                   .alert(session.error?.localizedDescription ?? "Error", isPresented: .constant(session.error != nil)) {
                       Button(action: session.dismissError) { Text("OK") }
                   }
                   .alert(session.agent.error?.localizedDescription ?? "Error", isPresented: .constant(session.agent.error != nil)) {
                       AsyncButton(action: session.end) { Text("OK") }
                   }
           }
       }
   }

   struct ContentView: View {
       @EnvironmentObject var session: Session

       var body: some View {
           if session.isConnected {
               AsyncButton(action: session.end) {
                   Text("Disconnect")
               }
               
               Text(String(describing: session.agent.agentState))
           } else {
               AsyncButton(action: session.start) {
                   Text("Connect")
               }
           }
       }
   }

   ```

   ---

   **Android**:

   ```kotlin
   val tokenRequestOptions = remember { TokenRequestOptions(roomName = "customRoom") }
   val tokenSource = remember {
       TokenSource.fromEndpoint(
           url = "http://localhost:3000/getToken",
           headers = mapOf("Authorization" to "Bearer ${getUserAuthToken()}"),
       ).cached()
   }
   val session = rememberSession(
       tokenSource = tokenSource,
       options = SessionOptions(
           tokenRequestOptions = tokenRequestOptions
       )
   )

   Column {
       SessionScope(session = session) { session ->
           val coroutineScope = rememberCoroutineScope()
           var shouldConnect by remember { mutableStateOf(false) }

           LaunchedEffect(shouldConnect) {
               if (shouldConnect) {

                   val result = session.start()

                   // Handle if the session fails to connect.
                   if (result.isFailure) {
                       Toast.makeText(context, "Error connecting to the session.", Toast.LENGTH_SHORT).show()
                       shouldConnect = false
                   }
               } else {
                   session.end()
               }
           }
           Button(onClick = { shouldConnect = !shouldConnect }) {
               Text(
                   if (shouldConnect) {
                       "Disconnect"
                   } else {
                       "Connect"
                   }
               )
           }
       }
   }

   ```

   ---

   **Flutter**:

   ```dart
   import 'package:livekit_client/livekit_client.dart' as sdk;
   import 'package:livekit_components/livekit_components.dart' as components;

   class MyApp extends StatefulWidget {
     @override
     State<MyApp> createState() => _MyAppState();
   }

   class _MyAppState extends State<MyApp> {
     final tokenSource = sdk.EndpointTokenSource(
       url: Uri.parse("http://localhost:3000/getToken"),
       headers: {'Authorization': 'Bearer ${getUserAuthToken()}'},
     );
     late final session = sdk.Session.fromConfigurableTokenSource(tokenSource);

     @override
     void dispose() {
       session.dispose();
       super.dispose();
     }

     @override
     Widget build(BuildContext context) {
       return components.SessionContext(
         session: session,
         child: ListenableBuilder(
           listenable: session,
           builder: (context, _) {
             if (session.error != null) {
               return AlertDialog(
                 title: Text('Error'),
                 content: Text(session.error!.message),
                 actions: [
                   TextButton(
                     onPressed: session.dismissError,
                     child: Text('OK'),
                   ),
                 ],
               );
             }

             if (session.isConnected) {
               return ElevatedButton(
                 onPressed: () => session.end(),
                 child: Text('Disconnect'),
               );
             } else {
               return ElevatedButton(
                 onPressed: () => session.start(),
                 child: Text('Connect'),
               );
             }
           },
         ),
       );
     }
   }

   ```

   ---

   **React Native**:

   ```typescript
   import { useEffect } from 'react';
   import { TokenSource } from 'livekit-client';
   import { useSession, SessionProvider } from '@livekit/components-react';

   // Create the TokenSource with auth headers for your protected endpoint.
   const tokenSource = TokenSource.endpoint("http://localhost:3000/getToken", {
     // TODO: Add your authentication here
     // headers: {
     //   Authorization: `Bearer ${getUserAuthToken()}`,
     // },
   });

   export const MyPage = () => {
     const session = useSession(tokenSource, { roomName: "room name to join" });

     // Start the session when the component mounts, and end the session when the component unmounts
     useEffect(() => {
       session.start();
       return () => {
         session.end();
       };
     }, []);

     return (
       <SessionProvider session={session}>
         {/* render the rest of your application here */}
       </SessionProvider>
     )
   }

   ```

   ---

   **Unity**:

   ```cs
   IEnumerator ConnectToRoom(Room room)
   {
       // Add auth headers for your protected endpoint.
       var headers = new[] { new StringPair { key = "Authorization", value = "Bearer <your token>" } };
       var tokenSource = new TokenSourceEndpoint("http://localhost:3000/getToken", headers);

       var fetch = tokenSource.FetchConnectionDetails(new TokenSourceFetchOptions());
       yield return fetch;

       var details = fetch.Result;
       yield return room.Connect(details.ServerUrl, details.ParticipantToken, new RoomOptions());
   }

   ```

## Production endpoint examples

These examples implement the standard endpoint format in common backend frameworks, and support agent dispatch. Each example has `TODO` comments at the points where you add your own authentication and authorization.

**Next.js (App Router)**:

Complete example using Next.js App Router with TypeScript:

```typescript
// app/api/token/route.ts
import { randomUUID } from 'node:crypto';
import { NextRequest, NextResponse } from 'next/server';
import { AccessToken, RoomAgentDispatch, RoomConfiguration } from 'livekit-server-sdk';

type User = { id: string; name: string };

// TODO: Replace with the names of the agents that a client can dispatch.
const ALLOWED_AGENTS = ['my-agent'];

// TODO: Replace with the authentication for your app. Return the user for a valid
// request, or null. This placeholder rejects every request.
async function authenticate(request: NextRequest): Promise<User | null> {
  return null;
}

// TODO: Replace with the rule for which rooms a user can join.
// This placeholder denies every room.
async function canJoinRoom(user: User, roomName: string): Promise<boolean> {
  return false;
}

export async function POST(request: NextRequest) {
  try {
    const user = await authenticate(request);
    if (!user) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const apiKey = process.env.LIVEKIT_API_KEY;
    const apiSecret = process.env.LIVEKIT_API_SECRET;
    const serverUrl = process.env.LIVEKIT_URL;

    if (!apiKey || !apiSecret || !serverUrl) {
      return NextResponse.json({ error: 'Server configuration error' }, { status: 500 });
    }

    const body = (await request.json().catch(() => null)) ?? {};

    // Check that the user can join the requested room. Without a room name, create a new room.
    const requestedRoom = typeof body.room_name === 'string' ? body.room_name : '';
    if (requestedRoom && !(await canJoinRoom(user, requestedRoom))) {
      return NextResponse.json({ error: 'Forbidden' }, { status: 403 });
    }
    const roomName = requestedRoom || `room-${randomUUID()}`;

    const at = new AccessToken(apiKey, apiSecret, {
      // The identity comes from the authenticated user, not from the request.
      identity: String(user.id),

      // The client sets these values. Don't use them for roles or permissions.
      name: body.participant_name ?? user.name,
      metadata: body.participant_metadata ?? '',
      attributes: body.participant_attributes ?? {},
      ttl: '10m',
    });

    at.addGrant({
      roomJoin: true,
      room: roomName,
      canPublish: true,
      canSubscribe: true,
    });

    // Validate `room_config`. Copy only the fields that your app allows.
    const agent = body.room_config?.agents?.[0];
    if (agent) {
      if (!ALLOWED_AGENTS.includes(agent.agent_name)) {
        return NextResponse.json({ error: 'Agent not allowed' }, { status: 400 });
      }
      // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
      if (agent.deployment) {
        return NextResponse.json({ error: 'Deployment not allowed' }, { status: 400 });
      }
      at.roomConfig = new RoomConfiguration({
        agents: [
          new RoomAgentDispatch({
            agentName: agent.agent_name,
            // The client sets the agent metadata. Handle it as user input in your agent.
            metadata: String(agent.metadata ?? ''),
          }),
        ],
      });
    }

    const participantToken = await at.toJwt();

    return NextResponse.json(
      {
        server_url: serverUrl,
        participant_token: participantToken,
      },
      { status: 201 }
    );
  } catch (error) {
    console.error('Token generation error:', error);
    return NextResponse.json({ error: 'Failed to generate token' }, { status: 500 });
  }
}

```

---

**Django**:

Complete example using Django:

```python
# views.py or api/views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from google.protobuf import json_format
import json
import os
import uuid
from livekit import api

# TODO: Replace with the names of the agents that a client can dispatch.
ALLOWED_AGENTS = ['my-agent']

# TODO: Replace with the authentication for your app. Return the user for a valid
# request, or None. This placeholder rejects every request.
def authenticate(request):
    return None

# TODO: Replace with the rule for which rooms a user can join.
# This placeholder denies every room.
def can_join_room(user, room_name):
    return False

@csrf_exempt
@require_http_methods(["POST"])
def get_token(request):
    try:
        user = authenticate(request)
        if not user:
            return JsonResponse({'error': 'Unauthorized'}, status=401)

        try:
            body = json.loads(request.body or '{}')
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return JsonResponse({'error': 'Invalid request body'}, status=400)

        # NOTE: The below is fine for a self contained example, but consider making these environment
        # variables django settings instead: https://docs.djangoproject.com/en/6.0/topics/settings/
        api_key = os.getenv('LIVEKIT_API_KEY')
        api_secret = os.getenv('LIVEKIT_API_SECRET')
        server_url = os.getenv('LIVEKIT_URL')

        if not all([api_key, api_secret, server_url]):
            return JsonResponse(
                {'error': 'Server configuration error'},
                status=500
            )

        # Check that the user can join the requested room. Without a room name, create a new room.
        room_name = body.get('room_name')
        if not isinstance(room_name, str):
            room_name = ''
        if room_name and not can_join_room(user, room_name):
            return JsonResponse({'error': 'Forbidden'}, status=403)
        room_name = room_name or f'room-{uuid.uuid4()}'

        # The identity comes from the authenticated user, not from the request.
        token = api.AccessToken(api_key, api_secret) \
            .with_identity(str(user['id'])) \
            .with_grants(api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
            ))

        # The client sets these values. Don't use them for roles or permissions.
        token = token.with_name(body.get('participant_name') or user['name'])
        if body.get('participant_metadata'):
            token = token.with_metadata(body['participant_metadata'])
        if body.get('participant_attributes'):
            token = token.with_attributes(body['participant_attributes'])

        # Validate `room_config`. Copy only the fields that your app allows.
        try:
            room_config = json_format.ParseDict(
                body.get('room_config') or {}, api.RoomConfiguration(), ignore_unknown_fields=True
            )
        except json_format.ParseError:
            return JsonResponse({'error': 'Invalid room configuration'}, status=400)
        if room_config.agents:
            agent = room_config.agents[0]
            if agent.agent_name not in ALLOWED_AGENTS:
                return JsonResponse({'error': 'Agent not allowed'}, status=400)
            # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
            if agent.deployment:
                return JsonResponse({'error': 'Deployment not allowed'}, status=400)
            # The client sets the agent metadata. Handle it as user input in your agent.
            dispatch = api.RoomAgentDispatch(agent_name=agent.agent_name, metadata=agent.metadata)
            token = token.with_room_config(api.RoomConfiguration(agents=[dispatch]))

        participant_token = token.to_jwt()

        return JsonResponse(
            {
                'server_url': server_url,
                'participant_token': participant_token,
            },
            status=201
        )
    except Exception as e:
        print(f'Token generation error: {e}')
        return JsonResponse(
            {'error': 'Failed to generate token'},
            status=500
        )

```

Add to your `urls.py`:

```python
from django.urls import path
from .views import get_token

urlpatterns = [
    path('api/token', get_token, name='get_token'),
]

```

---

**FastAPI**:

Complete example using FastAPI:

```python
# main.py or api/token.py
import os
import uuid
from typing import Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from google.protobuf import json_format
from livekit import api
from pydantic import BaseModel

app = FastAPI()

# TODO: Replace with the names of the agents that a client can dispatch.
ALLOWED_AGENTS = ['my-agent']


# The endpoint doesn't read `participant_identity`.
class TokenRequest(BaseModel):
    room_name: Optional[str] = None
    participant_name: Optional[str] = None
    participant_metadata: Optional[str] = None
    participant_attributes: Optional[Dict[str, str]] = None
    room_config: Optional[dict] = None


class User(BaseModel):
    id: str
    name: str


# TODO: Replace with the authentication for your app. Return the user for a valid
# request, or raise a 401 error. This placeholder rejects every request.
async def authenticate(authorization: str = Header(default='')) -> User:
    raise HTTPException(status_code=401, detail='Unauthorized')


# TODO: Replace with the rule for which rooms a user can join.
# This placeholder denies every room.
async def can_join_room(user: User, room_name: str) -> bool:
    return False


@app.post('/api/token', status_code=201)
async def get_token(request: TokenRequest, user: User = Depends(authenticate)):
    api_key = os.getenv('LIVEKIT_API_KEY')
    api_secret = os.getenv('LIVEKIT_API_SECRET')
    server_url = os.getenv('LIVEKIT_URL')

    if not all([api_key, api_secret, server_url]):
        raise HTTPException(status_code=500, detail='Server configuration error')

    # Check that the user can join the requested room. Without a room name, create a new room.
    if request.room_name and not await can_join_room(user, request.room_name):
        raise HTTPException(status_code=403, detail='Forbidden')
    room_name = request.room_name or f'room-{uuid.uuid4()}'

    # The identity comes from the authenticated user, not from the request.
    token = (
        api.AccessToken(api_key, api_secret)
        .with_identity(user.id)
        .with_grants(api.VideoGrants(room_join=True, room=room_name))
    )

    # The client sets these values. Don't use them for roles or permissions.
    token = token.with_name(request.participant_name or user.name)
    if request.participant_metadata:
        token = token.with_metadata(request.participant_metadata)
    if request.participant_attributes:
        token = token.with_attributes(request.participant_attributes)

    # Validate `room_config`. Copy only the fields that your app allows.
    try:
        room_config = json_format.ParseDict(
            request.room_config or {}, api.RoomConfiguration(), ignore_unknown_fields=True
        )
    except json_format.ParseError:
        raise HTTPException(status_code=400, detail='Invalid room configuration')
    if room_config.agents:
        agent = room_config.agents[0]
        if agent.agent_name not in ALLOWED_AGENTS:
            raise HTTPException(status_code=400, detail='Agent not allowed')
        # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
        if agent.deployment:
            raise HTTPException(status_code=400, detail='Deployment not allowed')
        # The client sets the agent metadata. Handle it as user input in your agent.
        dispatch = api.RoomAgentDispatch(agent_name=agent.agent_name, metadata=agent.metadata)
        token = token.with_room_config(api.RoomConfiguration(agents=[dispatch]))

    return {
        'server_url': server_url,
        'participant_token': token.to_jwt(),
    }

```

---

**Ruby on Rails**:

Complete example using Ruby on Rails:

```ruby
# app/controllers/token_controller.rb
require 'livekit'

class TokenController < ApplicationController
  # In an API-only app, remove this line.
  skip_before_action :verify_authenticity_token

  # TODO: Replace with the names of the agents that a client can dispatch.
  ALLOWED_AGENTS = ['my-agent'].freeze

  def create
    begin
      user = authenticate
      return render json: { error: 'Unauthorized' }, status: 401 unless user

      api_key = ENV['LIVEKIT_API_KEY']
      api_secret = ENV['LIVEKIT_API_SECRET']
      server_url = ENV['LIVEKIT_URL']

      unless api_key && api_secret && server_url
        return render json: { error: 'Server configuration error' }, status: 500
      end

      # Check that the user can join the requested room. Without a room name, create a new room.
      requested_room = params[:room_name] if params[:room_name].is_a?(String)
      if requested_room.present? && !can_join_room?(user, requested_room)
        return render json: { error: 'Forbidden' }, status: 403
      end
      room_name = requested_room.presence || "room-#{SecureRandom.uuid}"

      token = LiveKit::AccessToken.new(
        api_key: api_key,
        api_secret: api_secret
      )

      # The identity comes from the authenticated user, not from the request.
      token.identity = user.id.to_s

      # The client sets these values. Don't use them for roles or permissions.
      token.name = params[:participant_name] || user.name
      token.metadata = params[:participant_metadata] if params[:participant_metadata]
      token.attributes = params[:participant_attributes].to_unsafe_h if params[:participant_attributes]

      token.video_grant = LiveKit::VideoGrant.from_hash(
        roomJoin: true,
        room: room_name,
        canPublish: true,
        canSubscribe: true
      )

      # Validate `room_config`. Copy only the fields that your app allows.
      agent = params.dig(:room_config, :agents, 0)
      if agent
        unless ALLOWED_AGENTS.include?(agent[:agent_name])
          return render json: { error: 'Agent not allowed' }, status: 400
        end
        # To allow a deployment, check it against a list of allowed values and set it on the dispatch.
        if agent[:deployment].present?
          return render json: { error: 'Deployment not allowed' }, status: 400
        end
        token.room_config = LiveKit::Proto::RoomConfiguration.new(
          agents: [
            LiveKit::Proto::RoomAgentDispatch.new(
              agent_name: agent[:agent_name],
              # The client sets the agent metadata. Handle it as user input in your agent.
              metadata: agent[:metadata].to_s
            )
          ]
        )
      end

      participant_token = token.to_jwt

      render json: {
        server_url: server_url,
        participant_token: participant_token
      }, status: 201
    rescue => e
      Rails.logger.error "Token generation error: #{e.message}"
      Rails.logger.error e.backtrace.join("\n")
      render json: { error: 'Failed to generate token' }, status: 500
    end
  end

  private

  # TODO: Replace with the authentication for your app. Return the user for a valid
  # request, or nil. This placeholder rejects every request.
  def authenticate
    nil
  end

  # TODO: Replace with the rule for which rooms a user can join.
  # This placeholder denies every room.
  def can_join_room?(user, room_name)
    false
  end
end

```

Add to your `config/routes.rb`:

```ruby
Rails.application.routes.draw do
  post '/api/token', to: 'token#create'
end

```

---

**Spring Boot (Java)**:

Complete example using Spring Boot:

```java
// TokenController.java
package com.example.api;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.google.protobuf.InvalidProtocolBufferException;
import com.google.protobuf.util.JsonFormat;
import io.livekit.server.AccessToken;
import io.livekit.server.CanPublish;
import io.livekit.server.CanSubscribe;
import io.livekit.server.RoomJoin;
import io.livekit.server.RoomName;
import livekit.LivekitAgentDispatch.RoomAgentDispatch;
import livekit.LivekitRoom.RoomConfiguration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;
import java.util.Map;
import java.util.UUID;
// On Spring Boot 3, import com.fasterxml.jackson.databind.JsonNode.
import tools.jackson.databind.JsonNode;

@RestController
@RequestMapping("/api")
public class TokenController {

    // TODO: Replace with the names of the agents that a client can dispatch.
    private static final List<String> ALLOWED_AGENTS = List.of("my-agent");

    @Value("${livekit.api.key}")
    private String apiKey;

    @Value("${livekit.api.secret}")
    private String apiSecret;

    @Value("${livekit.url}")
    private String serverUrl;

    // TODO: Replace with the authentication for your app. Return the user for a valid
    // request, or null. This placeholder rejects every request.
    private User authenticate(String authorization) {
        return null;
    }

    // TODO: Replace with the rule for which rooms a user can join.
    // This placeholder denies every room.
    private boolean canJoinRoom(User user, String roomName) {
        return false;
    }

    @PostMapping("/token")
    public ResponseEntity<?> getToken(
            @RequestHeader(value = "Authorization", required = false) String authorization,
            @RequestBody TokenRequest request) {
        try {
            User user = authenticate(authorization);
            if (user == null) {
                return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                    .body(Map.of("error", "Unauthorized"));
            }

            // Check that the user can join the requested room. Without a room name, create a new room.
            boolean roomRequested = request.roomName() != null && !request.roomName().isEmpty();
            if (roomRequested && !canJoinRoom(user, request.roomName())) {
                return ResponseEntity.status(HttpStatus.FORBIDDEN)
                    .body(Map.of("error", "Forbidden"));
            }
            String roomName = roomRequested
                ? request.roomName()
                : "room-" + UUID.randomUUID();

            AccessToken token = new AccessToken(apiKey, apiSecret);
            // The identity comes from the authenticated user, not from the request.
            token.setIdentity(user.id());

            // The client sets these values. Don't use them for roles or permissions.
            token.setName(request.participantName() != null
                ? request.participantName()
                : user.name());
            if (request.participantMetadata() != null) {
                token.setMetadata(request.participantMetadata());
            }
            if (request.participantAttributes() != null) {
                token.getAttributes().putAll(request.participantAttributes());
            }

            token.addGrants(
                new RoomJoin(true),
                new RoomName(roomName),
                new CanPublish(true),
                new CanSubscribe(true));

            // Validate `room_config`. Copy only the fields that your app allows.
            RoomConfiguration.Builder roomConfig = RoomConfiguration.newBuilder();
            if (request.roomConfig() != null && !request.roomConfig().isNull()) {
                try {
                    JsonFormat.parser().ignoringUnknownFields()
                        .merge(request.roomConfig().toString(), roomConfig);
                } catch (InvalidProtocolBufferException e) {
                    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                        .body(Map.of("error", "Invalid room_config"));
                }
            }
            if (roomConfig.getAgentsCount() > 0) {
                RoomAgentDispatch agent = roomConfig.getAgents(0);
                if (!ALLOWED_AGENTS.contains(agent.getAgentName())) {
                    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                        .body(Map.of("error", "Agent not allowed"));
                }
                // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
                if (!agent.getDeployment().isEmpty()) {
                    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                        .body(Map.of("error", "Deployment not allowed"));
                }
                RoomAgentDispatch dispatch = RoomAgentDispatch.newBuilder()
                    .setAgentName(agent.getAgentName())
                    // The client sets the agent metadata. Handle it as user input in your agent.
                    .setMetadata(agent.getMetadata())
                    .build();
                token.setRoomConfiguration(RoomConfiguration.newBuilder().addAgents(dispatch).build());
            }

            return ResponseEntity.status(HttpStatus.CREATED).body(Map.of(
                "server_url", serverUrl,
                "participant_token", token.toJwt()));
        } catch (Exception e) {
            System.err.println("Token generation error: " + e.getMessage());
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(Map.of("error", "Failed to generate token"));
        }
    }

    public record User(String id, String name) {}

    // Request DTO
    public record TokenRequest(
        @JsonProperty("room_name") String roomName,
        @JsonProperty("participant_name") String participantName,
        @JsonProperty("participant_metadata") String participantMetadata,
        @JsonProperty("participant_attributes") Map<String, String> participantAttributes,
        @JsonProperty("room_config") JsonNode roomConfig) {}
}

```

### Adding authentication

Each example has an `authenticate` function for you to replace. It reads the credential from the request and returns the user. For a request with no valid credential, it returns no user, and the endpoint returns a `401` status code.

The user has an ID and a name:

- **ID**: A unique string that doesn't change for that user. The endpoint uses it as the participant identity, so it must not contain personal information. See [Tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants.md).
- **Name**: The default display name for the participant.

These are common approaches:

- **JWT validation**: Verify a JWT from your authentication service.
- **Session validation**: Check for a valid user session.
- **API key validation**: Validate an API key in the request headers, and look up the user that owns the key.
- **OAuth**: Verify an access token from your OAuth provider.

#### Verifying a signed token

This `authenticate` function for the Next.js example verifies a JWT that your app signs with a shared secret:

```typescript
import jwt from 'jsonwebtoken';

async function authenticate(request: NextRequest): Promise<User | null> {
  const BEARER_TOKEN_PREFIX = 'Bearer ';
  const authHeader = request.headers.get('Authorization');
  if (!authHeader?.startsWith(BEARER_TOKEN_PREFIX)) {
    return null;
  }

  try {
    const token = authHeader.substring(BEARER_TOKEN_PREFIX.length);
    const payload = jwt.verify(token, process.env.JWT_SECRET!, { algorithms: ['HS256'] });
    if (typeof payload === 'string' || !payload.sub) {
      return null;
    }
    // The user comes from the verified JWT, not from the request body.
    return { id: payload.sub, name: payload.name ?? payload.sub };
  } catch {
    return null;
  }
}

```

If you use an authentication provider, such as Auth0 or Clerk, verify the token with the SDK or public keys from the provider. Also check the issuer and audience.

The client sends the JWT in the `Authorization` header. See [Sending authentication headers](#sending-authentication-headers).

#### Reading a session cookie

This `authenticate` function for the Django example reads the user from the session authentication in Django:

```python
def authenticate(request):
    if not request.user.is_authenticated:
        return None
    return {'id': request.user.pk, 'name': request.user.get_username()}

```

With cookie authentication, keep the CSRF protection of your framework on for the endpoint. Send the CSRF token from the client in the request headers. In the Django example, remove the `@csrf_exempt` decorator. In the Ruby on Rails example, remove the `skip_before_action :verify_authenticity_token` line.

In JavaScript, a request to an endpoint on the same origin sends the session cookie. For an endpoint on another origin, pass `credentials: 'include'` in the request options of `TokenSource.endpoint`. In your CORS configuration, allow only the origin of your app.

### Authorizing rooms

The endpoint calls `canJoinRoom` when a request has a room name. LiveKit creates a room when the first participant joins, so this function also decides who can create a room.

This example is for an app where each user has one room. The room name contains the user ID, so the ID must not contain personal information:

```typescript
async function canJoinRoom(user: User, roomName: string): Promise<boolean> {
  return roomName === `support-${user.id}`;
}

```

If a room can have more than one user, look up the room in your database and check that the user is a member.
