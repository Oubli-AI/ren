from livekit.protocol.agent_dispatch import RoomAgentDispatch
      
# In your webhook handler
async def handle_whatsapp_call_webhook(webhook_data):
    try:
        response = await lkapi.connector.accept_whatsapp_call(
            api.AcceptWhatsAppCallRequest(
                whatsapp_phone_number_id="<whatsapp-business-phone-number-id>",
                whatsapp_api_key="<meta-access-token>",
                whatsapp_cloud_api_version="27.0",
                whatsapp_call_id=webhook_data.call_id,
                sdp=webhook_data.sdp,
                room_name="whatsapp-connector-room",
                agents=[RoomAgentDispatch(agent_name="whatsapp-agent")],
                # Block until the inbound party (your agent) joins the room before returning.
                wait_until_answered=True,
            )
        )
    except api.ServerError as e:
        # The agent did not join the conversation.
        print(f"Failed to accept WhatsApp call: {e.message}")

