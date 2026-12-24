async with AMD(session, voicemail_instructions=None) as detector:
    # Create the SIP participant here.
    result = await detector.execute()

if result.category is AMDCategory.MACHINE_VM:
    ctx.shutdown("voicemail")

