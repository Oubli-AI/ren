# Applies immediately and stays active for the session's lifetime.
mock_tools(MyAgent, {"lookup_weather": _mock_weather_tool}, session=session)
await session.start(agent=MyAgent(), room=ctx.room)

