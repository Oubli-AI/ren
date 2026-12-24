from livekit.agents.beta import Instructions
from livekit.agents.beta.workflows import GetEmailTask, InstructionParts

task = GetEmailTask(
    instructions=InstructionParts(
        persona="You are Riley, a friendly intake assistant collecting a contact email.",
        # `extra` is itself modality-aware: confirm out loud for voice, stay quiet for text
        extra=Instructions(
            audio="Confirm the spelling out loud, letter by letter, for unusual domains.",
            text="Accept the email exactly as typed; only re-prompt if it's clearly malformed.",
        ),
    )
)

