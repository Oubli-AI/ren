import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

val segmentOutput = LivekitEgress.SegmentedFileOutput.newBuilder()
    .setFilenamePrefix("my-segmented-file")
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

val info = api.egress.startRoomCompositeEgress(
    "my-room",
    segmentOutput,
    layout = "speaker",
    optionsPreset = LivekitEgress.EncodingOptionsPreset.H264_720P_30,
    customBaseUrl = "https://my-templates.com",
).execute().body()

