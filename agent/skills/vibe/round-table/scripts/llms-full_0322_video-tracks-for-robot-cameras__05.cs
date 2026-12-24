IEnumerator PublishCamera(Room room)
{
    const int width = 1280;
    const int height = 720;

    var texture = new Texture2D(
        width, height, TextureFormat.RGBA32, false);
    var source = new TextureVideoSource(texture);
    var track = LocalVideoTrack.CreateVideoTrack(
        "front_camera", source, room);

    var options = new TrackPublishOptions
    {
        Source = TrackSource.SourceCamera
    };

    var publish = room.LocalParticipant.PublishTrack(track, options);
    yield return publish;
    if (publish.IsError) yield break;

    // Fill texture with width * height * 4 bytes of RGBA pixels, then
    // call texture.Apply(). The source reads it on each update.
    source.Start();
    StartCoroutine(source.Update());
}

