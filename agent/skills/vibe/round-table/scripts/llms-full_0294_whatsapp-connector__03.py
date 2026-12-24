from livekit import api
from livekit.protocol.agent_dispatch import RoomAgentDispatch

lkapi = api.LiveKitAPI()

res = await lkapi.connector.dial_whatsapp_call(
    api.DialWhatsAppCallRequest(
        whatsapp_phone_number_id="whatsapp-business-phone-number-id",
        whatsapp_to_phone_number="user-number-to-dial",
        whatsapp_cloud_api_version="27.0",
        whatsapp_api_key="your-meta-access-token",
        destination_country="US",  # optional
        room_name="whatsapp-connector-test",  # optional
        participant_identity="test-identity",  # optional
        participant_name="test-user",  # optional
        agents=[RoomAgentDispatch(agent_name="my-agent")],
    )
)

