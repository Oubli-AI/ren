import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
val info = api.egress.updateLayout(egressId, "grid-light").execute().body()

