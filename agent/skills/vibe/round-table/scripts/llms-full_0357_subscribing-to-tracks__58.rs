while let Some(event) = room_events.recv().await {
    let RoomEvent::TrackSubscribed { publication, .. } = event else { continue };
    if publication.kind() == TrackKind::Video {
        publication.set_video_quality(VideoQuality::Low);
    }
}

