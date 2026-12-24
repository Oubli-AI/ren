from livekit.agents import Agent, RunContext
from livekit.agents.llm import function_tool
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant for an online furniture store.",
            llm=openai.realtime.GPTLiveModel(),
            tools=[openai.tools.WebSearch()],  # replace with any supported provider tool
        )

    @function_tool
    async def check_order_status(self, context: RunContext, order_id: str) -> str:
        """Check the delivery status of an order.

        Args:
            order_id: The order reference, such as A1042.
        """
        return f"Order {order_id} is shipped, arriving Thursday."

