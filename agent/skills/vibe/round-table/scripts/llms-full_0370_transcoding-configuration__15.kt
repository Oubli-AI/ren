import io.livekit.server.LiveKitAPI
import livekit.LivekitIngress
import livekit.LivekitModels

val api = LiveKitAPI.createClient()

val videoOptions = LivekitIngress.IngressVideoOptions.newBuilder()
    .setName("my-video")
    .setSource(LivekitModels.TrackSource.CAMERA)
    .setOptions(
        LivekitIngress.IngressVideoEncodingOptions.newBuilder()
            .setVideoCodec(LivekitModels.VideoCodec.H264_BASELINE)
            .setFrameRate(30.0)
            .addLayers(
                LivekitModels.VideoLayer.newBuilder()
                    .setQuality(LivekitModels.VideoQuality.HIGH)
                    .setWidth(1920)
                    .setHeight(1080)
                    .setBitrate(4_500_000),
            ),
    )
    .build()
val audioOptions = LivekitIngress.IngressAudioOptions.newBuilder()
    .setName("my-audio")
    .setSource(LivekitModels.TrackSource.MICROPHONE)
    .setOptions(
        LivekitIngress.IngressAudioEncodingOptions.newBuilder()
            .setAudioCodec(LivekitModels.AudioCodec.OPUS)
            .setBitrate(64_000)
            .setChannels(1),
    )
    .build()

val info = api.ingress.createIngress(
    name = "my-ingress",
    roomName = "my-room",
    participantIdentity = "my-participant",
    participantName = "My Participant",
    inputType = LivekitIngress.IngressInput.RTMP_INPUT,
    enableTranscoding = true,
    videoOptions = videoOptions,
    audioOptions = audioOptions,
).execute().body()
val ingressId = info?.ingressId

