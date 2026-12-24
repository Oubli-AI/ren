from livekit.agents.beta.tools import EndCallTool
from livekit.agents import Agent

class CustomerServiceAgent(Agent):
    def __init__(self):
        end_call_tool = EndCallTool()
        super().__init__(
            instructions="You are a helpful customer service agent.",
            tools=end_call_tool.tools,
        )

