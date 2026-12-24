from livekit import api
import os

agent_name = "my-agent"  # Optional: for agent dispatch

token = api.AccessToken(os.environ['LIVEKIT_API_KEY'], os.environ['LIVEKIT_API_SECRET']) \
    .with_identity("identity") \
    .with_name("name") \
    .with_grants(api.VideoGrants(
        room_join=True,
        room="my-room",
    ))

# Optional: Add agent dispatch for 1:1 agent applications
if agent_name:
    token = token.with_room_config(
        api.RoomConfiguration(
            agents=[
                api.RoomAgentDispatch(
                    agent_name=agent_name
                )
            ],
        ),
    )

token = token.to_jwt()

