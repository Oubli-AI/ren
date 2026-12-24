from livekit.agents import ErrorEvent

@session.on("error")
def on_error(ev: ErrorEvent):
    if ev.error.recoverable:
        return

    logger.error(f"Unrecoverable error from {type(ev.source).__name__}: {ev.error}")

    session.say(
        "I'm having trouble connecting right now. Please try again shortly.",
        allow_interruptions=False,
    )

