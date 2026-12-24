from livekit.rtc import AudioStream
from livekit.plugins import ai_coustics  # or krisp

stream = AudioStream.from_track(
    track=track,
    noise_cancellation=ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_S),
    # or ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_L)
    # or krisp.voice_isolation()
    # or krisp.voice_isolation_telephony()  # tuned for SIP participants
)

