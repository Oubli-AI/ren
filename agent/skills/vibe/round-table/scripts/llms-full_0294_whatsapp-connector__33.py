from livekit.protocol.agent_dispatch import RoomAgentDispatch
      
# ... other parameters
agents=[
    RoomAgentDispatch(
        agent_name="whatsapp-agent",
        metadata='{"language": "en", "department": "sales"}',
    ),
],

