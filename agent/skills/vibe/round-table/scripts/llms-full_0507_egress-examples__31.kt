import io.livekit.server.EncodedOutputs
import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

// a placeholder RTMP output is needed to ensure stream urls can be added to it later
val streamOutput = LivekitEgress.StreamOutput.newBuilder()
    .setProtocol(LivekitEgress.StreamProtocol.RTMP)
    .build()
val segmentOutput = LivekitEgress.SegmentedFileOutput.newBuilder()
    .setFilenamePrefix("my-hls-file")
    .setPlaylistName("my-playlist.m3u8")
    .setLivePlaylistName("my-live-playlist.m3u8")
    .setSegmentDuration(2)
    .setS3(
        LivekitEgress.S3Upload.newBuilder()
            .setBucket("")
            .setAccessKey("")
            .setSecret("")
            .setForcePathStyle(true)
    )
    .build()

val outputs = EncodedOutputs(null, streamOutput, segmentOutput, null)

var info = api.egress.startTrackCompositeEgress(
    "my-room",
    outputs,
    "TR_AUDIO_TRACK_ID",
    "TR_VIDEO_TRACK_ID",
    optionsPreset = LivekitEgress.EncodingOptionsPreset.H264_1080P_30,
).execute().body()

// add new output URL to the stream
info = api.egress.updateStream(
    info!!.egressId,
    listOf("rtmp://new-server.com/live/stream-key"),
).execute().body()

// remove an output URL from the stream
info = api.egress.updateStream(
    info!!.egressId,
    emptyList(),
    listOf("rtmp://new-server.com/live/stream-key"),
).execute().body()

