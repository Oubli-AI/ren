from livekit.agents import Agent, AgentSession, ChatContext, RunContext, function_tool, inference
from livekit.agents.llm import ToolFlag

# The subagent. A separate, more capable model with its own context, so deep
# reasoning never inflates the tokens on a conversational turn.
reasoner = inference.LLM(model="google/gemini-3.1-pro")


class ResearchAssistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a research assistant. Answer simple questions yourself, "
                "briefly and conversationally. For questions that need real "
                "analysis, call analyze. While it runs, say in one short sentence "
                "that you're looking into it, then keep helping with whatever else "
                "the user asks. Never answer the delegated question yourself while "
                "the analysis is running. When the analysis arrives, always deliver "
                "it and name the question it answers."
            ),
        )

    # CANCELLABLE lets the LLM stop the analysis when the user moves on, so
    # abandoned reasoning stops consuming tokens. Rejecting a repeat of the
    # same question keeps the agent from paying for the same reasoning twice.
    @function_tool(
        flags=ToolFlag.CANCELLABLE,
        on_duplicate="reject",
        duplicate_scope="name_and_args",
    )
    async def analyze(self, ctx: RunContext, question: str) -> str:
        """Analyze a question that needs careful, multi-step reasoning.

        Args:
            question: The question to analyze.
        """
        # This first update is what makes the tool non-blocking. The primary
        # agent voices an acknowledgement and the conversation continues.
        await ctx.update(f"Started analyzing: {question}")

        # The subagent gets a focused context, not the conversation history.
        reasoner_ctx = ChatContext()
        reasoner_ctx.add_message(
            role="system",
            content=(
                "Analyze the question thoroughly. Answer in at most three "
                "sentences, in plain language a voice agent can read aloud."
            ),
        )
        reasoner_ctx.add_message(role="user", content=question)

        # Filler speech covers the silent intervals while the subagent runs.
        async with ctx.with_filler(
            "Still working through it.", delay=5, interval=10, max_steps=3
        ):
            response = await reasoner.chat(chat_ctx=reasoner_ctx).collect()

        # The return value is voiced as a follow-up reply once the agent is idle.
        return response.text


session = AgentSession(
    # ... stt, tts, etc.
    # The primary agent. A latency-optimized model keeps every turn fast.
    llm=inference.LLM(model="google/gemma-4-31b-it"),
)

await session.start(agent=ResearchAssistant(), room=ctx.room)

