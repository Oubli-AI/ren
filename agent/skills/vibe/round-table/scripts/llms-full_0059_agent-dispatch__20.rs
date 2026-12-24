use livekit_api::access_token::{AccessToken, VideoGrants};
use livekit_protocol::{RoomAgentDispatch, RoomConfiguration};

fn create_token_with_agent_dispatch() -> Result<String, Box<dyn std::error::Error>> {
    let token = AccessToken::with_api_key(
        &std::env::var("LIVEKIT_API_KEY")?,
        &std::env::var("LIVEKIT_API_SECRET")?,
    )
    .with_identity("my-participant")
    .with_grants(VideoGrants { room_join: true, room: "my-room".to_string(), ..Default::default() })
    .with_room_config(RoomConfiguration {
        agents: vec![RoomAgentDispatch {
            agent_name: "test-agent".to_string(),
            metadata: "{\"user_id\": \"12345\"}".to_string(),
            ..Default::default()
        }],
        ..Default::default()
    })
    .to_jwt()?;
    Ok(token)
}

