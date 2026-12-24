llm.FallbackAdapter(
    [
        openai.responses.LLM(model="gpt-4o"),
        openai.LLM.with_azure(model="gpt-4o", ...),
    ],
    sticky=True,
)

