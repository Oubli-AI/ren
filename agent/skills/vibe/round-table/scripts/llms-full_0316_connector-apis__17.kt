import io.livekit.server.WhatsAppCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch

val dialResponse = api.connector.dialWhatsAppCall(
    whatsappPhoneNumberId = System.getenv("WHATSAPP_PHONE_NUMBER_ID"),
    whatsappToPhoneNumber = System.getenv("WHATSAPP_TO_PHONE_NUMBER"),
    whatsappApiKey = System.getenv("WHATSAPP_API_KEY"),
    whatsappCloudApiVersion = "27.0",
    options = WhatsAppCallOptions(
        destinationCountry = "US",
        roomName = "whatsapp-connector-test",
        participantIdentity = "test-identity",
        participantName = "test-user",
        agents = listOf(
            RoomAgentDispatch.newBuilder()
                .setAgentName("my-agent")
                .build(),
        ),
    ),
).execute()

