from livekit import api
from livekit.protocol.rtc import SessionDescription

await lkapi.connector.connect_whatsapp_call(
    api.ConnectWhatsAppCallRequest(
        whatsapp_call_id=call_id,  # from the Meta webhook
        sdp=SessionDescription(
            type="answer",
            sdp=sdp_from_webhook,
        ),
    )
)

