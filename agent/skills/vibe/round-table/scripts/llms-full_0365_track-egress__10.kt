import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient()
val info = api.egress.startTrackEgress(
    "my-room",
    "wss://my-websocket-server.com",
    "TR_XXXXXXXXXXXX",
).execute().body()
val egressId = info?.egressId

