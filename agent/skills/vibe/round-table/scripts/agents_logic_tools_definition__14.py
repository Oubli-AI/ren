import asyncio

from livekit.agents import Agent, RunContext, function_tool


class MyAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a voice agent.")

    @function_tool
    async def get_order_status(self, order_id: str, run_ctx: RunContext) -> str | None:
        """Look up the status of an order when the user asks about it.

        Args:
            order_id: The ID of the order to look up.
        """
        # Start the lookup and wait for it to finish or be interrupted
        wait_for_result = asyncio.ensure_future(self._lookup_order(order_id))
        await run_ctx.speech_handle.wait_if_not_interrupted([wait_for_result])

        if run_ctx.speech_handle.interrupted:
            # The user spoke first: cancel the lookup and skip the reply by returning None.
            # Returning None records an empty result for the call and asks for no reply.
            wait_for_result.cancel()
            return None

        # The lookup finished without interruption: return its result to the LLM
        return wait_for_result.result()

    async def _lookup_order(self, order_id: str) -> str:
        # Simulate a short lookup, such as a database or API query
        await asyncio.sleep(2)
        return f"Order {order_id} shipped and arrives tomorrow"

