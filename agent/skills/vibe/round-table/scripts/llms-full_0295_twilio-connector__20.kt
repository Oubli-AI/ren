import livekit.LivekitAgentDispatch.RoomAgentDispatch
import livekit.LivekitConnectorTwilio.ConnectTwilioCallRequest.TwilioCallDirection

val response = api.connector.connectTwilioCall(
    twilioCallDirection = TwilioCallDirection.TWILIO_CALL_DIRECTION_OUTBOUND,
    options = TwilioCallOptions(
        roomName = "support-room",
        participantIdentity = "caller-123",
        agents = listOf(
            RoomAgentDispatch.newBuilder()
                .setAgentName("customer-support-bot")
                .setMetadata("""{"language": "en", "queue": "technical"}""")
                .build(),
        ),
    ),
).execute()

