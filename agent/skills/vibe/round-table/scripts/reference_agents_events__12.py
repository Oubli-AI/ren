from livekit.agents.utils.audio import audio_frames_from_file
from livekit.agents import ErrorEvent

custom_audio = "path/to/error_message.ogg"

@session.on("error")
def on_error(ev: ErrorEvent):
    if ev.error.recoverable:
        return

    # Bypass TTS by providing pre-recorded audio frames
    session.say(
        "I'm sorry, I'm having trouble connecting right now. Please try again shortly.",
        audio=audio_frames_from_file(custom_audio),
        allow_interruptions=False,
    )

