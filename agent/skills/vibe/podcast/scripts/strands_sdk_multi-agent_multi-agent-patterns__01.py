from strands import Agent

# A specialized agent, passed directly to an orchestrator's tools
weather_agent = Agent(
    name="weather_agent",
    description="Answers questions about the weather.",
    system_prompt="You are a weather specialist.",
)

# The orchestrator calls the specialist when the query fits
orchestrator = Agent(
    system_prompt=(
        "Route weather questions to weather_agent; answer the rest yourself."
    ),
    tools=[weather_agent],
)

orchestrator("What should I pack for Seattle this weekend?")
