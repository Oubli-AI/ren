IEnumerator PublishMicrophone(Room room)
{
    // Warm up the microphone. On mobile, this triggers the permission prompt.
    Microphone.Start(null, true, 10, 44100);

    var audioObject = new GameObject("Microphone");
    var source = new MicrophoneSource(Microphone.devices[0], audioObject);
    var track = LocalAudioTrack.CreateAudioTrack("my-audio-track", source, room);

    var options = new TrackPublishOptions { Source = TrackSource.SourceMicrophone };
    var publish = room.LocalParticipant.PublishTrack(track, options);
    yield return publish;

    if (publish.IsError)
    {
        Object.Destroy(audioObject);
        yield break;
    }

    source.Start();
}

