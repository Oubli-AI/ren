import io.livekit.server.LiveKitAPI
import io.livekit.server.SipCallError
import io.livekit.server.ServerError

fun transferParticipant(roomName: String, participantIdentity: String) {
    // Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment.
    val api = LiveKitAPI.createClient()

    val transferTo = "tel:+14155550100"

    val response = api.sip.transferSipParticipant(
        roomName,
        participantIdentity,
        transferTo,
        io.livekit.server.TransferSipParticipantOptions(playDialtone = false),
    ).execute()

    if (response.isSuccessful) {
        println("SIP participant transferred successfully")
    } else {
        // Decode the error once: reading the response body consumes it
        val error = ServerError.from(response)
        // Why the transfer failed, for example STR_REJECTED
        val transferReason = error?.metadata?.get("sip_transfer_reason")
        if (transferReason != null) {
            println("Transfer failure reason: $transferReason")
        }
        if (error is SipCallError) {
            // Only set when the destination or its provider reports a SIP status
            println("SIP error code: ${error.sipStatusCode}")
            println("SIP error message: ${error.sipStatus}")
        } else if (transferReason == null) {
            println("Error transferring SIP participant: ${error?.code} ${error?.message}")
        }
    }
}

