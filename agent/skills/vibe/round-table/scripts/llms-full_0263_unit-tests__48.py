from livekit.agents import AgentServer, JobContext, mock_tools

server = AgentServer()


@server.rtc_session(on_simulation_end=on_simulation_end)
async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()

    tool_mocks = {}
    if sim := ctx.simulation_context():
        # Seed deterministic state from the scenario's userdata.
        inventory = build_fake_inventory(sim.userdata()["available_rooms"])
        tool_mocks = build_tool_mocks(inventory)
    else:
        inventory = production_inventory()

    session = AgentSession(userdata=Userdata(inventory=inventory), ...)

    # Mock the agent's tools in a simulation so runs are reproducible. The LLM
    # still sees the real tool schemas; only execution is intercepted.
    mock_tools(MyAgent, tool_mocks, session=session)
    await session.start(agent=MyAgent(), room=ctx.room)

