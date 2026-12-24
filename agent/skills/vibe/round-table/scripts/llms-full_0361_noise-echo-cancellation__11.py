from livekit import rtc
from livekit.plugins import ai_coustics

# Pass as the noise_cancellation argument in AudioInputOptions:
noise_cancellation=lambda params: None
    if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_AGENT
    else ai_coustics.audio_enhancement(
        model=ai_coustics.EnhancerModel.QUAIL_L
    ),

