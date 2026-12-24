// Create this before calling room.Connect
_platformAudio = new PlatformAudio();

IEnumerator PublishMicrophone(Room room)
{
    // Start capture. On Android, this awaits the microphone permission prompt.
    yield return _platformAudio.StartRecording();

    // Default options enable echo cancellation, noise suppression, and auto gain control.
    var source = new PlatformAudioSource(_platformAudio, AudioProcessingOptions.Default);
    var track = LocalAudioTrack.CreateAudioTrack("my-audio-track", source, room);

    var options = new TrackPublishOptions { Source = TrackSource.SourceMicrophone };
    var publish = room.LocalParticipant.PublishTrack(track, options);
    yield return publish;

    if (publish.IsError)
    {
        Debug.LogError("Failed to publish microphone track");
        source.Dispose();
    }
}

