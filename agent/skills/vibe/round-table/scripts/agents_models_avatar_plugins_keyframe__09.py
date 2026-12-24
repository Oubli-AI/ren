from livekit.agents import Agent, RunContext, function_tool
from livekit.plugins import keyframe
from livekit.plugins.keyframe import Emotion

class AvatarAgent(Agent):
    def __init__(self, avatar: keyframe.AvatarSession) -> None:
        super().__init__(
            instructions=(
                "You are a friendly voice assistant with an avatar. "
                "Use the set_emotion tool to change your facial expression "
                "whenever the conversation mood shifts."
            ),
        )
        self._avatar = avatar

    @function_tool()
    async def set_emotion(self, context: RunContext, emotion: Emotion) -> str:
        """Set the avatar's facial expression to match the conversation mood.

        Args:
            emotion: The expression to show.
        """
        await self._avatar.set_emotion(emotion)
        return f"Expression set to {emotion}"

