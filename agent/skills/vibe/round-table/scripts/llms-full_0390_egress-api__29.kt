import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
val info = api.egress.stopEgress("egressId").execute().body()

