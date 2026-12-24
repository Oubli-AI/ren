import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
val info = api.ingress.deleteIngress("ingress-id").execute().body()

