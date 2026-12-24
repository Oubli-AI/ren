# In your webhook handler
def handle_whatsapp_call_webhook(webhook_data)
  request = LiveKit::Proto::AcceptWhatsAppCallRequest.new(
    whatsapp_phone_number_id: '<whatsapp-business-phone-number-id>',
    whatsapp_api_key: '<meta-access-token>',
    whatsapp_cloud_api_version: '27.0',
    whatsapp_call_id: webhook_data.call_id,
    sdp: webhook_data.sdp,
    room_name: 'whatsapp-connector-room',
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: 'whatsapp-agent')],
    # Block until the inbound party (your agent) joins the room before returning.
    wait_until_answered: true
  )
  begin
    response = lkapi.connector.accept_whatsapp_call(request)
  rescue LiveKit::ServerError => e
    # The agent did not join the conversation.
    puts "Failed to accept WhatsApp call: #{e.message}"
  end
end

