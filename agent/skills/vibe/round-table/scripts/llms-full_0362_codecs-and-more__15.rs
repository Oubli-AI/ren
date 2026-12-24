let source = NativeAudioSource::new(AudioSourceOptions::default(), 48_000, 2, 1000);
let track = LocalAudioTrack::create_audio_track("microphone", RtcAudioSource::Native(source));

let options = TrackPublishOptions {
    audio_encoding: audio::MUSIC_HIGH_QUALITY_STEREO.encoding.clone().into(),
    dtx: false,
    red: false,
    source: TrackSource::Microphone,
    ..Default::default()
};
room.local_participant()
    .publish_track(LocalTrack::Audio(track), options)
    .await?;

