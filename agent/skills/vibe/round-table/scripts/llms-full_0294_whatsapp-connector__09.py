from livekit.protocol.rtc import SessionDescription
   
res = await lkapi.connector.connect_whatsapp_call(
    api.ConnectWhatsAppCallRequest(
        whatsapp_call_id=call.id,
        sdp=SessionDescription(type="answer", sdp=call.session.sdp),
    )
)

