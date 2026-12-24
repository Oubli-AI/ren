handle = session.say("Hello world", allow_interruptions=False)

try:
    handle.interrupt()
except RuntimeError:
    handle.interrupt(force=True)

