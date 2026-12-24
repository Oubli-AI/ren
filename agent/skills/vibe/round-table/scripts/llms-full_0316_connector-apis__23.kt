import io.livekit.server.WhatsAppCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch
import livekit.LivekitRtc.SessionDescription

val res = api.connector.acceptWhatsAppCall(
    whatsappPhoneNumberId = System.getenv("WHATSAPP_PHONE_NUMBER_ID"),
    whatsappApiKey = System.getenv("WHATSAPP_API_KEY"),
    whatsappCloudApiVersion = "27.0",
    whatsappCallId = callId, // from the Meta webhook
    sdp = SessionDescription.newBuilder()
        .setType("offer")
        .setSdp(sdpFromWebhook)
        .build(),
    options = WhatsAppCallOptions(
        roomName = "my-room",
        agents = listOf(
            RoomAgentDispatch.newBuilder()
                .setAgentName("my-agent")
                .build(),
        ),
    ),
).execute()

