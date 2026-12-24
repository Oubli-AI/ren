session = AgentSession(
    llm=google.realtime.RealtimeModel(
        model="gemini-3.8-live",
        vertexai=True,
        project="my-project",
        location="eu",
    ),
)

