async with AMD(session, opening_text="Hi, this is Alex from Acme Dental.") as detector:
    # Create the SIP participant here.
    result = await detector.execute()

