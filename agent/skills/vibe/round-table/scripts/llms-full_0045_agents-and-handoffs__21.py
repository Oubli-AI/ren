from livekit.agents import Agent, inference

class CustomerServiceManager(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a customer service manager who can handle escalated issues.",
            tts=inference.TTS(model="fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a")
        )

