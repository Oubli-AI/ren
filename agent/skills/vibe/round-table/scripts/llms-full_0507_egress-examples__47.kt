import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

val output = LivekitEgress.Output.newBuilder()
    .setFile(
        LivekitEgress.FileOutput.newBuilder()
            .setFileType(LivekitEgress.EncodedFileType.MP4)
            .setFilepath("my-room.mp4")
    )
    .build()

val info = api.egress.startEgress(
    roomName = "my-room",
    template = LivekitEgress.TemplateSource.newBuilder().setLayout("grid").build(),
    outputs = listOf(output),
    storage = LivekitEgress.StorageConfig.newBuilder()
        .setS3(LivekitEgress.S3Upload.newBuilder().setBucket("my-bucket"))
        .build(),
).execute().body()

