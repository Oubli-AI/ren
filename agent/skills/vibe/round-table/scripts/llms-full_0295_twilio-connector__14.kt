import io.livekit.server.LiveKitAPI
import io.livekit.server.TwilioCallOptions
import livekit.LivekitAgentDispatch.RoomAgentDispatch
import livekit.LivekitConnectorTwilio.ConnectTwilioCallRequest.TwilioCallDirection

val api = LiveKitAPI.createClient(
    host = System.getenv("LIVEKIT_URL"),
    apiKey = System.getenv("LIVEKIT_API_KEY"),
    secret = System.getenv("LIVEKIT_API_SECRET"),
)

// In your webhook handler
fun handleIncomingCall(from: String, callSid: String): String {
    val response = api.connector.connectTwilioCall(
        twilioCallDirection = TwilioCallDirection.TWILIO_CALL_DIRECTION_INBOUND,
        options = TwilioCallOptions(
            roomName = "call-$callSid",
            participantIdentity = from,
            participantName = from,
            agents = listOf(
                RoomAgentDispatch.newBuilder()
                    .setAgentName("support-agent")
                    .build(),
            ),
        ),
    ).execute().body()!!

    // Return TwiML with the WebSocket URL
    return """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>This is LiveKit Twilio Connector.</Say>
    <Connect>
        <Stream url="${response.connectUrl}" />
    </Connect>
</Response>"""
}

