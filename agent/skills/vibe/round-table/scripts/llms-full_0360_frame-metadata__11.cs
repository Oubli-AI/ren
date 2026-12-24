using LiveKit;

var stream = new VideoStream(remoteVideoTrack);
stream.FrameReceived += frame =>
{
    var metadata = frame.Metadata;
    if (metadata == null) return;
    if (metadata.HasUserTimestamp)
    {
        // Compare against the local clock to measure latency.
    }
    if (metadata.HasFrameId)
    {
        // Detect gaps in the frame sequence.
    }
};
stream.Start();

// Pump the stream from a MonoBehaviour. Update() processes at most one frame
// per Unity tick, so FrameReceived only fires while this coroutine runs.
StartCoroutine(stream.Update());

