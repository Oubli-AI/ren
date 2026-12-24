import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

val output = LivekitEgress.Output.newBuilder()
    .setFile(LivekitEgress.FileOutput.newBuilder().setFilepath("my-track"))
    .build()

val info = api.egress.startEgress(
    roomName = "my-room",
    media = LivekitEgress.MediaSource.newBuilder()
        .setVideoTrackId("TR_VIDEO_TRACK_ID")
        .build(),
    outputs = listOf(output),
    optionsPreset = LivekitEgress.EncodingOptionsPreset.PASSTHROUGH,
    storage = LivekitEgress.StorageConfig.newBuilder()
        .setS3(LivekitEgress.S3Upload.newBuilder().setBucket("my-bucket"))
        .build(),
).execute().body()

