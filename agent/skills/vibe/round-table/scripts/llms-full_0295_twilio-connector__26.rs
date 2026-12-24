room.on_participant_connected(|participant| {
    println!("Twilio participant connected: {}", participant.identity());
});

room.on_participant_disconnected(|participant| {
    println!("Twilio participant disconnected: {}", participant.identity());
});

