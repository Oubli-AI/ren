from livekit.plugins import aws

# Nova Sonic 2.0 (default) - supports text input and 16 voices
session = AgentSession(
    llm=aws.realtime.RealtimeModel(),
)

# Nova Sonic 2.5 - supports text input and the same voices as Nova Sonic 2.0
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_2_5(
        voice="tiffany",
        turn_detection="MEDIUM"
    ),
)

# Or explicitly specify Nova Sonic 2.0
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_2(
        voice="tiffany",
        turn_detection="MEDIUM"
    ),
)

# Nova Sonic 1.0 - audio-only, 11 voices
session = AgentSession(
    llm=aws.realtime.RealtimeModel.with_nova_sonic_1(
        voice="matthew"
    ),
)

