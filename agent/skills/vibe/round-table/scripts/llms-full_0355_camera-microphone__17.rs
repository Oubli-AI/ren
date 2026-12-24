room.local_participant()
    .set_track_subscription_permissions(false, vec![
        ParticipantTrackPermission {
            participant_identity: "allowed-identity".into(),
            allow_all: true,
            allowed_track_sids: vec![],
        },
    ])
    .await?;

