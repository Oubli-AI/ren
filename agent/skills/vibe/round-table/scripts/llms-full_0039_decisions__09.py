import asyncio
import logging

from livekit.agents import Agent, inference, llm

logger = logging.getLogger("agent")

DECISIONS = {
    "handoff": llm.Probability("The caller asks to speak with a person."),
}


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a helpful voice assistant.")
        self._decision_model = inference.DecisionModel("openai/gpt-6-luna-decisions")
        # Keep a reference so that the task isn't garbage collected.
        self._decision_tasks: set[asyncio.Task] = set()

    async def on_user_turn_completed(
        self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage
    ) -> None:
        chat_ctx = turn_ctx.copy()
        chat_ctx.insert(new_message)

        task = asyncio.create_task(self._evaluate(chat_ctx))
        self._decision_tasks.add(task)
        task.add_done_callback(self._decision_tasks.discard)

    async def _evaluate(self, chat_ctx: llm.ChatContext) -> None:
        response = await self._decision_model.evaluate(input=chat_ctx, decisions=DECISIONS)
        handoff = response.results.get("handoff")
        if handoff and handoff.value > 0.8:
            logger.info("caller likely wants a human")

