from livekit import api

await lkapi.connector.disconnect_whatsapp_call(
    api.DisconnectWhatsAppCallRequest(
        whatsapp_call_id=dial_res.whatsapp_call_id,
        whatsapp_api_key=os.environ["WHATSAPP_API_KEY"],
    )
)

