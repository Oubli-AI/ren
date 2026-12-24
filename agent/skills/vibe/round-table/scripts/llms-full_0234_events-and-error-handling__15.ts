import { voice, stt, tts, llm, multimodal } from '@livekit/agents';

session.on(voice.AgentSessionEventTypes.Error, (ev) => {
  if (ev.error.recoverable) {
    return;
  }

  // LLM, TTS, and realtime model are recreated each response — safe to continue
  if (
    ev.source instanceof tts.TTS ||
    ev.source instanceof llm.LLM ||
    ev.source instanceof multimodal.RealtimeModel
  ) {
    ev.error.recoverable = true;
    return;
  }

  // STT persists for the session — reset the agent to restart the stream
  if (ev.source instanceof stt.STT) {
    session.updateAgent(session.currentAgent);
    ev.error.recoverable = true;
    return;
  }
});

