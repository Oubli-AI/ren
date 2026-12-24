use livekit_api::services::room::UpdateParticipantOptions;
use livekit_protocol::ParticipantPermission;

// Promotes an audience member to a speaker
api.room().update_participant(&room_name, &identity, UpdateParticipantOptions {
    permission: Some(ParticipantPermission {
        can_subscribe: true,
        can_publish: true,
        can_publish_data: true,
        ..Default::default()
    }),
    ..Default::default()
}).await?;

// ...and later move them back to audience
api.room().update_participant(&room_name, &identity, UpdateParticipantOptions {
    permission: Some(ParticipantPermission {
        can_subscribe: true,
        can_publish: false,
        can_publish_data: true,
        ..Default::default()
    }),
    ..Default::default()
}).await?;

