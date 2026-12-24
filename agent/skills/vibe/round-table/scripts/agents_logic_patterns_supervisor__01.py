from dataclasses import dataclass
from livekit.agents import Agent, AgentTask, function_tool


# Typed result returned when LookupOrderTask completes.
@dataclass
class OrderLookupResult:
    order_id: str
    status: str


# Typed result returned when UpdateAddressTask completes.
@dataclass
class AddressUpdateResult:
    address: str


# The generic parameter ties this task to the type it returns.
class LookupOrderTask(AgentTask[OrderLookupResult]):
    def __init__(self, chat_ctx=None) -> None:
        super().__init__(
            instructions=(
                "Ask the customer for their order number. "
                "If they don't have one, ask them to check their email."
            ),
            chat_ctx=chat_ctx,
        )

    async def on_enter(self) -> None:
        await self.session.generate_reply(
            instructions="Ask for the order number."
        )

    # Task-internal tool. The task's LLM calls this when the user
    # provides an order number. Calling self.complete(...) ends the
    # task and returns the typed result to the supervisor.
    @function_tool()
    async def order_number_collected(self, order_id: str) -> None:
        """Call when the customer has provided their order number."""
        # In a real system, look up the order in your database here.
        self.complete(OrderLookupResult(order_id=order_id, status="shipped"))


class UpdateAddressTask(AgentTask[AddressUpdateResult]):
    def __init__(self, chat_ctx=None) -> None:
        super().__init__(
            instructions=(
                "Collect the customer's new shipping address: street, city, "
                "state, and zip code. Read it back to confirm before completing."
            ),
            chat_ctx=chat_ctx,
        )

    async def on_enter(self) -> None:
        await self.session.generate_reply(
            instructions="Ask for the new shipping address."
        )

    @function_tool()
    async def address_confirmed(self, address: str) -> None:
        """Call once the customer has confirmed their new address."""
        self.complete(AddressUpdateResult(address=address))


class CustomerServiceAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a customer service representative. Greet the caller "
                "and ask how you can help. Route their request:\n"
                "- For questions about order status, call lookup_order.\n"
                "- For shipping address changes, call update_address.\n"
                "After a tool returns, summarize the outcome and ask whether "
                "the caller needs anything else."
            ),
        )

    # Routing tool called by the supervisor's LLM to delegate to
    # the specialist task. The tool body instantiates and awaits the task,
    # then returns its result string back to the LLM, which uses it to
    # continue the conversation.
    @function_tool()
    async def lookup_order(self) -> str:
        """Use when the customer wants to check the status of an order."""
        result = await LookupOrderTask(
            chat_ctx=self.chat_ctx.copy(exclude_instructions=True),
        )
        return f"Order {result.order_id} is {result.status}."

    @function_tool()
    async def update_address(self) -> str:
        """Use when the customer wants to change their shipping address."""
        result = await UpdateAddressTask(
            chat_ctx=self.chat_ctx.copy(exclude_instructions=True),
        )
        return f"Updated shipping address to: {result.address}."

