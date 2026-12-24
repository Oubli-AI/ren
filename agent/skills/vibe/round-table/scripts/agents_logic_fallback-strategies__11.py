# Restart the current model with a fresh session
await realtime_llm.restart_session()

# Or switch to the next available model
await realtime_llm.restart_session(switch_model=True)

