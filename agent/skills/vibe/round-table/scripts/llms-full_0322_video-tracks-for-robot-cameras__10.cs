room.TrackSubscribed += (track, publication, participant) =>
{
    if (track is not RemoteVideoTrack video) return;
    if (video.Name != "front_camera") return;

    var stream = new VideoStream(video);
    stream.TextureReceived += texture =>
    {
        // Render the frame, run inference, or save it.
        Debug.Log($"{texture.width}x{texture.height}");
    };

    stream.Start();
    StartCoroutine(stream.Update());
};

