void OnRoomConnected(Room room)
{
    room.TrackSubscribed += OnTrackSubscribed;
}

private void OnTrackSubscribed(IRemoteTrack track, RemoteTrackPublication publication, RemoteParticipant participant)
{
    switch (track)
    {
        case RemoteVideoTrack video: AddRemoteVideoTrack(video); break;
        case RemoteAudioTrack audio: AddRemoteAudioTrack(audio); break;
    }
}

private void AddRemoteVideoTrack(RemoteVideoTrack videoTrack)
{
    var image = GetComponent<RawImage>();
    var stream = new VideoStream(videoTrack);
    stream.TextureReceived += tex => image.texture = tex;

    stream.Start();
    StartCoroutine(stream.Update());
}

// Keep a reference to each AudioStream so you can Dispose() it when the track unsubscribes.
private readonly Dictionary<string, AudioStream> _audioStreams = new();

private void AddRemoteAudioTrack(RemoteAudioTrack audioTrack)
{
    var audioObject = new GameObject();
    var source = audioObject.AddComponent<AudioSource>();
    _audioStreams[audioTrack.Sid] = new AudioStream(audioTrack, source);
}

