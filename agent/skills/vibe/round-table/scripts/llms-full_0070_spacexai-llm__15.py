from livekit.plugins import anthropic

agent = MyAgent(
    llm=anthropic.LLM(model="claude-sonnet-4-6"),
    tools=[anthropic.ComputerUse(display_width_px=1280, display_height_px=720)],  # replace with any supported provider tool
)

