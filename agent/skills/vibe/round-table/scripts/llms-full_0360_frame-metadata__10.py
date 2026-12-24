from livekit import rtc

# Inspect the features negotiated for this publication.
features = publication.frame_metadata_features

stream = rtc.VideoStream.from_track(video_track)
async for event in stream:
    metadata = event.metadata
    if metadata is None:
        continue
    if metadata.HasField("user_timestamp"):
        # Compare against the local clock to measure latency.
        ...
    if metadata.HasField("frame_id"):
        # Detect gaps in the frame sequence.
        ...

