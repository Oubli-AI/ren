from livekit.plugins import mistralai

agent = MyAgent(
    llm=mistralai.LLM(model="mistral-medium-latest"),
    tools=[
        mistralai.tools.WebSearch(),  # replace with any supported provider tool
    ],
)

