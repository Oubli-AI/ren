IEnumerator PublishScreenShare(Room room)
{
    var source = new ScreenVideoSource();
    var track = LocalVideoTrack.CreateVideoTrack("my-video-track", source, room);

    var publish = room.LocalParticipant.PublishTrack(track, new TrackPublishOptions());
    yield return publish;

    if (publish.IsError)
    {
        Debug.LogError("Failed to publish screen share track");
        yield break;
    }

    Debug.Log("Track published!");
    // Start the source and pump frames on each Unity update.
    source.Start();
    StartCoroutine(source.Update());
}

