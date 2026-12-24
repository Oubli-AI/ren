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

