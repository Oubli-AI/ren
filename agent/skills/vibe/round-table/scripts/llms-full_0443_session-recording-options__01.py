# Follow the project setting (default)
await session.start(agent)

# Record everything the project setting allows
await session.start(agent, record=True)

# Record nothing
await session.start(agent, record=False)

# Record audio only
await session.start(
    agent,
    record={"audio": True, "traces": False, "logs": False, "transcript": False},
)

# Redact this session even if the project setting is off
await session.start(agent, record={"redaction": True})

