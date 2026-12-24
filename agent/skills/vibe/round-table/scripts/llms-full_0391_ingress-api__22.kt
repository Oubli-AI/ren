import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
// roomName is optional; leave empty to list all Ingress.
val infos = api.ingress.listIngress(roomName = "my-room").execute().body()

