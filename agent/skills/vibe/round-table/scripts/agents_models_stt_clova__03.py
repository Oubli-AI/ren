from livekit.plugins import clova

session = AgentSession(
    stt = clova.STT(
      language="ko-KR",
    ),
    # ... llm, tts, etc.
)

