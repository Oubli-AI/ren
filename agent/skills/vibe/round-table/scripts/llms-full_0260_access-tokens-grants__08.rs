use livekit_api::access_token;
use std::env;

fn create_subscribe_only_token() -> Result<String, access_token::AccessTokenError> {
    let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
    let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

    access_token::AccessToken::with_api_key(&api_key, &api_secret)
        .with_identity("participant-identity")
        .with_grants(access_token::VideoGrants {
            room_join: true,
            room: "my-room".to_string(),
            can_subscribe: Some(true),
            can_publish: Some(false),
            can_publish_data: Some(false),
            ..Default::default()
        })
        .to_jwt()
}

