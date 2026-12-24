IEnumerator PublishSensor(Room room)
{
    var publish = room.LocalParticipant.PublishDataTrack(
        "rgb_sensor");
    yield return publish;
    if (publish.IsError) yield break;

    var track = publish.Track;
    var sensor = new MyRgbSensor(sensorConfig);

    // Maintain ~30 FPS publish rate.
    while (track.IsPublished())
    {
        yield return new WaitForSeconds(1f / 30f);
        var reading = sensor.LatestReading();

        track.TryPush(new DataTrackFrame(
            reading.Value, // 3 bytes
            reading.Timestamp));
    }
}

