from livekit.agents import ErrorEvent, llm, multimodal, stt, tts

@session.on("error")
def on_error(ev: ErrorEvent):
    if ev.error.recoverable:
        return

    # LLM, TTS, and realtime model are recreated each response — safe to continue
    if isinstance(ev.source, (tts.TTS, llm.LLM, multimodal.RealtimeModel)):
        ev.error.recoverable = True
        return

    # STT persists for the session — reset the agent to restart the stream
    if isinstance(ev.source, stt.STT):
        session.update_agent(session.current_agent)
        ev.error.recoverable = True
        return

