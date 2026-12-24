while let Some(event) = room_events.recv().await {
    let RoomEvent::ActiveSpeakersChanged { speakers } = event else { continue };
    for speaker in speakers {
        log::info!("{} is speaking (audio level: {})", speaker.identity(), speaker.audio_level());
    }
}

