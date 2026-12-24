import io.livekit.server.LiveKitAPI

val api = LiveKitAPI.createClient(host, apiKey, secret)
// non-specified fields are left unchanged
val info = api.ingress.updateIngress(
    "ingress-id",
    name = "my-other-ingress",
    roomName = "my-other-room",
    participantIdentity = "my-other-participant",
    participantName = "My Other Participant",
).execute().body()

