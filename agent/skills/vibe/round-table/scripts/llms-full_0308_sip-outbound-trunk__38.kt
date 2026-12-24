import io.livekit.server.LiveKitAPI
import livekit.LivekitSip

val api = LiveKitAPI.createClient()

// Replace an outbound trunk entirely.
val trunk = LivekitSip.SIPOutboundTrunkInfo.newBuilder()
    .setName("My replaced outbound trunk")
    .setAddress("sip.telnyx.com")
    .addAllNumbers(listOf("+16265550100"))
    .setTransport(LivekitSip.SIPTransport.SIP_TRANSPORT_AUTO)
    .setAuthUsername(System.getenv("SIP_AUTH_USERNAME") ?: "")
    .setAuthPassword(System.getenv("SIP_AUTH_PASSWORD") ?: "")
    .build()

val response = api.sip.updateSipOutboundTrunk(trunkId, trunk).execute()

if (!response.isSuccessful) {
    println(response.errorBody())
} else {
    val updatedTrunk = response.body()

    if (updatedTrunk != null) {
        println("Replaced outbound trunk: ${updatedTrunk}")
    }
}

