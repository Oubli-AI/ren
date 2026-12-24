while let Some(event) = room_events.recv().await {
    let RoomEvent::TrackSubscribed { track, .. } = event else { continue };
    let RemoteTrack::Audio(audio_track) = track else { continue };

    let rtc_track = audio_track.rtc_track();
    let mut audio_stream = NativeAudioStream::new(rtc_track, 48_000, 1);
    while let Some(frame) = audio_stream.next().await {
        // do something with audio frame
    }
    break;
}

