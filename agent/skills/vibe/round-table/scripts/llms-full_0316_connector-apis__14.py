from livekit import api
from livekit.protocol.agent_dispatch import RoomAgentDispatch

dial_res = await lkapi.connector.dial_whatsapp_call(
    api.DialWhatsAppCallRequest(
        whatsapp_phone_number_id=os.environ["WHATSAPP_PHONE_NUMBER_ID"],
        whatsapp_to_phone_number=os.environ["WHATSAPP_TO_PHONE_NUMBER"],
        whatsapp_cloud_api_version="27.0",
        whatsapp_api_key=os.environ["WHATSAPP_API_KEY"],
        destination_country="US",
        room_name="whatsapp-connector-test",
        participant_identity="test-identity",
        participant_name="test-user",
        agents=[RoomAgentDispatch(agent_name="my-agent")],
    )
)

