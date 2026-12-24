import io.livekit.server.LiveKitAPI
import livekit.LivekitEgress

val api = LiveKitAPI.createClient(host, apiKey, secret)

val fileOutput = LivekitEgress.DirectFileOutput.newBuilder()
    .setFilepath("{room_name}/{track_id}")
    .setAzure(
        LivekitEgress.AzureBlobUpload.newBuilder()
            .setAccountName("")
            .setAccountKey("")
            .setContainerName("")
    )
    .build()

val info = api.egress.startTrackEgress("my-room", fileOutput, "TR_TRACK_ID").execute().body()

