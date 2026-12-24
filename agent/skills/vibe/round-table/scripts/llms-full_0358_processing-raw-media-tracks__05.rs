let source = NativeAudioSource::new(AudioSourceOptions::default(), SAMPLE_RATE, NUM_CHANNELS, 1000);
let track = LocalAudioTrack::create_audio_track("mic", RtcAudioSource::Native(source));
let options = TrackPublishOptions { source: TrackSource::Microphone, ..Default::default() };
let publication = room.local_participant().publish_track(LocalTrack::Audio(track), options).await?;

