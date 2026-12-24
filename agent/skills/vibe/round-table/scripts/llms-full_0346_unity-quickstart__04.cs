IEnumerator PublishCamera(Room room)
{
    yield return Application.RequestUserAuthorization(UserAuthorization.WebCam);
    if (!Application.HasUserAuthorization(UserAuthorization.WebCam)) yield break;

    var webCamTexture = new WebCamTexture(WebCamTexture.devices[0].name, 1280, 720, 30);
    webCamTexture.Play();

    var source = new WebCameraSource(webCamTexture);
    var track = LocalVideoTrack.CreateVideoTrack("my-video-track", source, room);

    var options = new TrackPublishOptions
    {
        VideoCodec = VideoCodec.H264,
        Source = TrackSource.SourceCamera
    };
    var publish = room.LocalParticipant.PublishTrack(track, options);
    yield return publish;

    if (publish.IsError) yield break;

    // Start the source and pump frames on each Unity update.
    source.Start();
    StartCoroutine(source.Update());
}

