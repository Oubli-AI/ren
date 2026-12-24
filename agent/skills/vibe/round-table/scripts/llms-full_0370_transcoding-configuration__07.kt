import io.livekit.server.LiveKitAPI
import livekit.LivekitIngress
import livekit.LivekitModels

val api = LiveKitAPI.createClient()

val videoOptions = LivekitIngress.IngressVideoOptions.newBuilder()
    .setSource(LivekitModels.TrackSource.SCREEN_SHARE)
    .setPreset(LivekitIngress.IngressVideoEncodingPreset.H264_1080P_30FPS_3_LAYERS)
    .build()
val audioOptions = LivekitIngress.IngressAudioOptions.newBuilder()
    .setSource(LivekitModels.TrackSource.SCREEN_SHARE_AUDIO)
    .setPreset(LivekitIngress.IngressAudioEncodingPreset.OPUS_MONO_64KBS)
    .build()

val info = api.ingress.createIngress(
    name = "my-ingress",
    roomName = "my-room",
    participantIdentity = "my-participant",
    participantName = "My Participant",
    inputType = LivekitIngress.IngressInput.RTMP_INPUT,
    videoOptions = videoOptions,
    audioOptions = audioOptions,
).execute().body()
val ingressId = info?.ingressId

