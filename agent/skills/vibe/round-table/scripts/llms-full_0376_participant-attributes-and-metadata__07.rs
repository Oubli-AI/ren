// Receiving changes
while let Some(event) = room_events.recv().await {
    match event {
        RoomEvent::ParticipantAttributesChanged { changed_attributes, .. } => {
            log::info!("participant attributes changed: {:?}", changed_attributes);
        }
        RoomEvent::ParticipantMetadataChanged { old_metadata, metadata, .. } => {
            log::info!("metadata changed from {} to {}", old_metadata, metadata);
        }
        _ => {}
    }
}

// Updating local participant
room.local_participant()
    .set_attributes(HashMap::from([
        ("myKey".into(), "myValue".into()),
        ("myOtherKey".into(), "otherValue".into()),
    ]))
    .await?;
room.local_participant().set_metadata("some metadata".to_string()).await?;

