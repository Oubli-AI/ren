from livekit.agents.beta.tools import send_dtmf_events
from livekit.agents import Agent, function_tool

class IVRAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are an IVR navigation assistant. Help users navigate phone systems.",
            tools=[send_dtmf_events],
        )

