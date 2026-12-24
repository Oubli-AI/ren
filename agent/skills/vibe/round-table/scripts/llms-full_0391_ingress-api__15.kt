import io.livekit.server.LiveKitAPI
import livekit.LivekitIngress

val api = LiveKitAPI.createClient(host, apiKey, secret)
val info = api.ingress.createIngress(
    "my-ingress",
    roomName = "my-room",
    participantIdentity = "my-participant",
    participantName = "My Participant",
    inputType = LivekitIngress.IngressInput.URL_INPUT,
    url = "https://domain.com/video.m3u8", // or "srt://domain.com:7001"
).execute().body()

