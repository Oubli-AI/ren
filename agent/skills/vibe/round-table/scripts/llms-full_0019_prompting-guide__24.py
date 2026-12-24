from livekit.agents import room_io
from livekit.plugins import krisp

room_options = room_io.RoomOptions(
    audio_input=room_io.AudioInputOptions(
        noise_cancellation=krisp.voice_isolation(),
        # AGC is disabled by default with a noise cancellation model.
        # Set auto_gain_control=True to keep it enabled.
        auto_gain_control=True,
    ),
)

