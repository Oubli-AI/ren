from livekit.agents import Agent, ChatContext, ChatMessage, inference, llm

class PreResponseAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a helpful assistant.",
            llm=inference.LLM("openai/gpt-6-sol"),
        )
        # A smaller, faster model generates the filler phrase
        self._fast_llm = inference.LLM("openai/gpt-6-luna")
        self._fast_llm_prompt = llm.ChatMessage(
            role="system",
            content=[
                "Generate a short instant response to the user's message with 5 to 10 words.",
                "Do not answer the question directly. Examples: let me think about that, "
                "wait a moment, that's a good question.",
            ],
        )

    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage,
    ) -> None:
        # Trim the context: drop instructions and tool-call history, keep only recent items
        fast_ctx = turn_ctx.copy(
            exclude_instructions=True,
            exclude_function_call=True,
        ).truncate(max_items=3)
        fast_ctx.items.insert(0, self._fast_llm_prompt)
        fast_ctx.items.append(new_message)

        # Speak the filler without awaiting, so the main reply generates concurrently
        self.session.say(
            self._fast_llm.chat(chat_ctx=fast_ctx).to_str_iterable(),
            add_to_chat_ctx=False,
        )

