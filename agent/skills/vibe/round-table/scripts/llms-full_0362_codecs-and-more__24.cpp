auto source = std::make_shared<livekit::AudioSource>(48000, 1);
auto audio_track = livekit::LocalAudioTrack::createLocalAudioTrack("audio", source);

livekit::TrackPublishOptions options;
options.source = livekit::TrackSource::SOURCE_MICROPHONE;
options.red = false;

if (auto lp = room->localParticipant().lock()) {
  lp->publishTrack(audio_track, options);
}
else
{
  std::cerr << "Failed to get local participant\n";
  return;
}

