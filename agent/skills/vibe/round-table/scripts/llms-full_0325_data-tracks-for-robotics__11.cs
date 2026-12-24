room.DataTrackPublished += track =>
{
    if (track.Info.Name != "rgb_sensor") return;
    StartCoroutine(HandleRgbTrack(track));
};

IEnumerator HandleRgbTrack(RemoteDataTrack track)
{
    var stream = track.Subscribe();

    while (!stream.IsEos)
    {
        var read = stream.ReadFrame();
        yield return read;
        if (!read.IsCurrentReadDone) continue;

        var frame = read.Frame;
        if (frame.Payload.Length != 3 || frame.UserTimestamp == null)
        {
            Debug.LogError("Unexpected frame format");
            continue;
        }
        var rgb = frame.Payload;

        Debug.Log($"Reading @ T{frame.UserTimestamp}: " +
                  $"[{rgb[0]}, {rgb[1]}, {rgb[2]}]");
        // Example output: "Reading @ T180000: [255, 36, 124]"
    }

    stream.Close();
}

