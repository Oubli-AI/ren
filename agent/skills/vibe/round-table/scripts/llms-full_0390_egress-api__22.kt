import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
val egressInfos = api.egress.listEgress().execute().body()

