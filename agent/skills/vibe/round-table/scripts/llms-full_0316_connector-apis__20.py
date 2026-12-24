from livekit import api
from livekit.protocol.rtc import SessionDescription

res = await lkapi.connector.accept_whatsapp_call(
    api.AcceptWhatsAppCallRequest(
        whatsapp_phone_number_id=os.environ["WHATSAPP_PHONE_NUMBER_ID"],
        whatsapp_api_key=os.environ["WHATSAPP_API_KEY"],
        whatsapp_cloud_api_version="27.0",
        whatsapp_call_id=call_id,  # from the Meta webhook
        sdp=SessionDescription(
            type="offer",
            sdp=sdp_from_webhook,
        ),
        room_name="my-room",
        agents=[api.RoomAgentDispatch(agent_name="my-agent")],
    )
)

