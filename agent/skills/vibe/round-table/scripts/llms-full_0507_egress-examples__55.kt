import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

val output = LivekitEgress.Output.newBuilder()
    .setStream(
        LivekitEgress.StreamOutput.newBuilder()
            .setProtocol(LivekitEgress.StreamProtocol.RTMP)
            .addUrls("rtmps://live.example.com/live/stream-key")
    )
    .build()

val info = api.egress.startEgress(
    roomName = "",
    web = LivekitEgress.WebSource.newBuilder()
        .setUrl("https://my-page.com/scene")
        .setAwaitStartSignal(true)
        .build(),
    outputs = listOf(output),
).execute().body()

