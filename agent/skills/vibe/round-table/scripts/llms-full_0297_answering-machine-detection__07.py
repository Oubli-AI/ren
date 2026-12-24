async with AMD(session, gate_replies=False) as detector:
    # Create the SIP participant here.
    result = await detector.execute()

if result.category not in (AMDCategory.HUMAN, AMDCategory.UNCERTAIN):
    await session.interrupt(force=True)
    ctx.shutdown(result.category.value)

