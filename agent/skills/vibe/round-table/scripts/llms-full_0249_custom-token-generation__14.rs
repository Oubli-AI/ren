use livekit_api::access_token;
use std::env;

fn create_token(agent_name: Option<String>) -> Result<String, access_token::AccessTokenError> {
   let api_key = env::var("LIVEKIT_API_KEY").expect("LIVEKIT_API_KEY is not set");
   let api_secret = env::var("LIVEKIT_API_SECRET").expect("LIVEKIT_API_SECRET is not set");

   let mut token = access_token::AccessToken::with_api_key(&api_key, &api_secret)
      .with_identity("identity")
      .with_name("name")
      .with_grants(access_token::VideoGrants {
         room_join: true,
         room: "my-room".to_string(),
         ..Default::default()
      });

   // Optional: Add agent dispatch for 1:1 agent applications
   if let Some(agent_name) = agent_name {
       token = token.with_room_config(livekit::RoomConfiguration {
           agents: vec![livekit::AgentDispatch {
               agent_name,
               // deployment: "staging".to_string(), // Optional; empty = production
           }],
       });
   }

   token.to_jwt()
}

