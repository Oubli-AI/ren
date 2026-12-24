import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress
import livekit.LivekitModels

val api = LiveKitAPI.createClient(host, apiKey, secret)

val audio = LivekitEgress.AudioConfig.newBuilder()
    .addRoutes(
        LivekitEgress.AudioRoute.newBuilder()
            .setParticipantKind(LivekitModels.ParticipantInfo.Kind.AGENT)
            .setChannel(LivekitEgress.AudioChannel.AUDIO_CHANNEL_LEFT)
    )
    .addRoutes(
        LivekitEgress.AudioRoute.newBuilder()
            .setParticipantKind(LivekitModels.ParticipantInfo.Kind.STANDARD)
            .setChannel(LivekitEgress.AudioChannel.AUDIO_CHANNEL_RIGHT)
    )
    .build()

val output = LivekitEgress.Output.newBuilder()
    .setFile(
        LivekitEgress.FileOutput.newBuilder()
            .setFileType(LivekitEgress.EncodedFileType.OGG)
            .setFilepath("conversation.ogg")
    )
    .build()

val info = api.egress.startEgress(
    roomName = "my-room",
    media = LivekitEgress.MediaSource.newBuilder().setAudio(audio).build(),
    outputs = listOf(output),
    storage = LivekitEgress.StorageConfig.newBuilder()
        .setS3(LivekitEgress.S3Upload.newBuilder().setBucket("my-bucket"))
        .build(),
).execute().body()

