from livekit.agents import room_io
from livekit.plugins import ai_coustics  # or krisp

# ...
await session.start(
    # ...,
    room_options=room_io.RoomOptions(
        audio_input=room_io.AudioInputOptions(
            noise_cancellation=ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_S),
            # or ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_L)
            # or krisp.voice_isolation()
            # or krisp.voice_isolation_telephony()  # tuned for SIP participants
        ),
    ),
)
# ...

