use std::collections::HashMap;
use livekit_api::services::room::UpdateParticipantOptions;

api.room().update_participant("roomName", "participantIdentity", UpdateParticipantOptions {
    metadata: "new metadata".to_string(),
    attributes: HashMap::from([("myKey".to_string(), "myValue".to_string())]),
    ..Default::default()
}).await?;

