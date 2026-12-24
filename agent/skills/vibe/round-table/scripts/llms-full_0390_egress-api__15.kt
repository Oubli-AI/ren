import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
val info = api.egress.updateStream(
    "egressId",
    listOf("rtmp://new-url"),
    listOf("rtmp://old-url"),
).execute().body()

