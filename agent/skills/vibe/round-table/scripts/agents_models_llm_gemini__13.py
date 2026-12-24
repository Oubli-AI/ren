from livekit.plugins import google

agent = MyAgent(
    llm=google.LLM(model="gemini-3.5-flash"),
    tools=[google.tools.GoogleSearch()],  # replace with any supported provider tool
)

