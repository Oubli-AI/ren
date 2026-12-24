import io.livekit.server.LiveKitAPI
import livekit.LivekitIngress

val api = LiveKitAPI.createClient(host, apiKey, secret)
val info = api.ingress.createIngress(
    "my-ingress",
    roomName = "my-room",
    participantIdentity = "my-participant",
    participantName = "My Participant",
    // Or LivekitIngress.IngressInput.WHIP_INPUT
    inputType = LivekitIngress.IngressInput.RTMP_INPUT,
    // Transcode the input stream. Can only be false for WHIP.
    enableTranscoding = true,
).execute().body()

