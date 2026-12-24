session = AgentSession(
    # ... stt, tts, etc.
    llm=inference.LLM(model="google/gemma-4-31b-it"),
    tool_handling={
        "async_options": {
            "reply_maybe_covered_template": (
                "New results arrived from background tool calls "
                "(call_ids: {call_ids}).\n"
                "Deliver these results to the user now, naming the question "
                "they answer.\n"
                "Never reply with an empty response, and never claim you "
                "already covered them.\n"
                "Do not repeat, word for word, details you have already stated."
            ),
        },
    },
)

