from livekit.agents import Agent, function_tool


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a friendly support assistant.")

    @function_tool
    async def delegate(self, request: str) -> str:
        """Check order status and update shipping addresses."""
        # Send the request to your own service and return its answer
        return await answer_from_service(request)

