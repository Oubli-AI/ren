import io.livekit.server.EncodedOutputs
import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress
import livekit.LivekitModels

val api = LiveKitAPI.createClient(host, apiKey, secret)

val streamOutput = LivekitEgress.StreamOutput.newBuilder()
    .setProtocol(LivekitEgress.StreamProtocol.SRT)
    .addUrls("srt://my-srt-server:9999")
    .build()
val imageOutput = LivekitEgress.ImageOutput.newBuilder()
    .setCaptureInterval(5)
    .setWidth(1280)
    .setHeight(720)
    .setFilenamePrefix("{room_name}/{publisher_identity}")
    .setFilenameSuffix(LivekitEgress.ImageFileSuffix.IMAGE_SUFFIX_TIMESTAMP)
    .setAzure(
        LivekitEgress.AzureBlobUpload.newBuilder()
            .setAccountName("")
            .setAccountKey("")
            .setContainerName("")
    )
    .build()

val outputs = EncodedOutputs(null, streamOutput, null, imageOutput)

val encodingOptions = LivekitEgress.EncodingOptions.newBuilder()
    .setWidth(1280)
    .setHeight(720)
    .setFramerate(30)
    .setAudioCodec(LivekitModels.AudioCodec.AAC)
    .setAudioBitrate(128)
    .setVideoCodec(LivekitModels.VideoCodec.H264_HIGH)
    .setVideoBitrate(5000)
    .setKeyFrameInterval(2.0)
    .build()

val info = api.egress.startParticipantEgress(
    "my-room",
    "publisher-to-record",
    outputs,
    screenShare = false,
    optionsAdvanced = encodingOptions,
).execute().body()

