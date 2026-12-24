use livekit_api::access_token;
use livekit_protocol::{RoomAgentDispatch, RoomConfiguration};
use std::env;

fn create_token() -> Result<String, access_token::AccessTokenError> {
    let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
    let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

    let token = access_token::AccessToken::with_api_key(&api_key, &api_secret)
        .with_identity("rust-bot")
        .with_name("Rust Bot")
        .with_grants(access_token::VideoGrants {
             room_join: true,
             room: "my-room".to_string(),
             ..Default::default()
        })
        .with_room_config(RoomConfiguration {
            agents: vec![RoomAgentDispatch {
                agent_name: "my-agent".to_string(),
                metadata: "test-metadata".to_string(),
                // deployment: "staging".to_string(), // Optional; empty = production
                ..Default::default()
            }],
            ..Default::default()
        })
        .to_jwt();
    return token
}

