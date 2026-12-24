session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection="stt",
    ),
    stt=assemblyai.STT(
      model="universal-streaming-english",
      end_of_turn_confidence_threshold=0.4,
      min_turn_silence=400,
      max_turn_silence=1280,
    ),
    # ... llm, tts, etc.
)

