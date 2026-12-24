response = await lkapi.connector.connect_twilio_call(
    api.ConnectTwilioCallRequest(
        twilio_call_direction=api.ConnectTwilioCallRequest.TWILIO_CALL_DIRECTION_OUTBOUND,
        room_name="support-room",
        participant_identity="caller-123",
        agents=[
            api.RoomAgentDispatch(
                agent_name="customer-support-bot",
                metadata='{"language": "en", "queue": "technical"}',
            ),
        ],
    )
)

