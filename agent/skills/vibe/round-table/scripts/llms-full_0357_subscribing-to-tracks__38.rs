let mut options = RoomOptions::default();
options.auto_subscribe = false;
let (room, mut room_events) = Room::connect(url, token, options).await?;

// Subscribe to tracks published before this participant joined
for (_, participant) in room.remote_participants() {
    for (_, publication) in participant.track_publications() {
        publication.set_subscribed(true);
    }
}

// Subscribe to tracks as they are published
while let Some(event) = room_events.recv().await {
    let RoomEvent::TrackPublished { publication, .. } = event else { continue };
    publication.set_subscribed(true);
}

