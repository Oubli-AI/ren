from livekit.plugins import openai

llm = openai.LLM.with_openrouter(
    model="openai/gpt-6-sol",
    fallback_models=[
        "anthropic/claude-sonnet-4",
        "openai/gpt-6-sol",
    ],
)

