from livekit.agents import inference

llm = inference.LLM(
    model="openai/gpt-6-sol",
    extra_kwargs={"parallel_tool_calls": False},
)

