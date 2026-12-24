import io.livekit.server.ServerError
import io.livekit.server.WhatsAppCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch
import livekit.LivekitRtc.SessionDescription
      
// In your webhook handler
fun handleWhatsAppCallWebhook(webhookData: WhatsAppCallWebhook) {
    val response = connectorClient.acceptWhatsAppCall(
        whatsappPhoneNumberId = "<whatsapp-business-phone-number-id>",
        whatsappApiKey = "<meta-access-token>",
        whatsappCloudApiVersion = "27.0",
        whatsappCallId = webhookData.callId,
        sdp = webhookData.sdp,
        // Block until the inbound party (your agent) joins the room before returning.
        waitUntilAnswered = true,
        options = WhatsAppCallOptions(
            roomName = "whatsapp-connector-room",
            agents = listOf(
                RoomAgentDispatch.newBuilder()
                    .setAgentName("whatsapp-agent")
                    .build(),
            ),
        ),
    ).execute()
      
    if (!response.isSuccessful) {
        // The agent did not join the conversation.
        val error = ServerError.from(response)
        println("Failed to accept WhatsApp call: ${error?.message}")
    }
}

