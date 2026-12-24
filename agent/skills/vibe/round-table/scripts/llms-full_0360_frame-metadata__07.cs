using LiveKit;
using LiveKit.Proto;

// Negotiate the per-frame fields you want with the server.
var options = new TrackPublishOptions
{
    Source = TrackSource.SourceCamera,
}.WithFrameMetadataFeatures(
    FrameMetadataFeature.FmfUserTimestamp,
    FrameMetadataFeature.FmfFrameId);

// Invoked once per outgoing frame. Return null to send no metadata.
source.MetadataProvider = () => new FrameMetadata
{
    UserTimestamp = captureTimeUs,  // wall-clock microseconds
    FrameId = frameId,              // numeric identifier
};

var track = LocalVideoTrack.CreateVideoTrack("camera", source, room);
yield return room.LocalParticipant.PublishTrack(track, options);

