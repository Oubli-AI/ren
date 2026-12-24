while let Some(event) = room_events.recv().await {
    let RoomEvent::TrackSubscribed { publication, .. } = event else { continue };
    publication.set_enabled(false);
}

