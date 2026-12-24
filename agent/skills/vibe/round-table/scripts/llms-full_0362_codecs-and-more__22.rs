let source = NativeAudioSource::new(AudioSourceOptions::default(), 48_000, 1, 1000);
let track = LocalAudioTrack::create_audio_track("microphone", RtcAudioSource::Native(source));

let options = TrackPublishOptions {
    red: false,
    source: TrackSource::Microphone,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Audio(track), options)
    .await?;

