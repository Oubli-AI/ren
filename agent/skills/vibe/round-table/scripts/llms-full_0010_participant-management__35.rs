use livekit_api::services::room::UpdateParticipantOptions;

api.room().update_participant(&room_name, &identity, UpdateParticipantOptions {
    metadata: r#"{"some":"values"}"#.to_string(),
    ..Default::default()
}).await?;

