let robot_identity = ParticipantIdentity("robot-1".to_string());

while let Some(event) = room_events.recv().await {
    let RoomEvent::ParticipantAttributesChanged {
        participant,
        changed_attributes,
    } = event else { continue };

    if let Participant::Remote(participant) = participant
        && participant.identity() == robot_identity
        && let Some(state) = changed_attributes.get("operation_state")
    {
        println!("Robot state changed to {state}");
    }
}

