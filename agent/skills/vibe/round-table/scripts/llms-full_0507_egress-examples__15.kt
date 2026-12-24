import io.livekit.server.EncodedOutputs
import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

// We recommend using Google's auth library (google-auth-library-oauth2-http) to load the credentials file.
val credentials = GoogleCredentials.fromStream(FileInputStream("/path/to/credentials.json"))

val fileOutput = LivekitEgress.EncodedFileOutput.newBuilder()
    .setFilepath("myfile.mp4")
    .setGcp(
        LivekitEgress.GCPUpload.newBuilder()
            .setBucket("my-bucket")
            .setCredentials(credentials.toString())
    )
    .build()
val streamOutput = LivekitEgress.StreamOutput.newBuilder()
    .setProtocol(LivekitEgress.StreamProtocol.RTMP)
    .addUrls("rtmps://myserver.com/live/stream-key")
    .build()

val outputs = EncodedOutputs(fileOutput, streamOutput, null, null)

val info = api.egress.startWebEgress(
    "https://my-site.com",
    outputs,
    optionsPreset = LivekitEgress.EncodingOptionsPreset.PORTRAIT_H264_720P_30,
    audioOnly = false,
    videoOnly = false,
    awaitStartSignal = true,
).execute().body()

