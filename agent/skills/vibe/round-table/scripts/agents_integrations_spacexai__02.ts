import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  stt: new inference.STT({ model: 'xai/stt-2', language: 'en' }),
  llm: new inference.LLM({ model: 'xai/grok-4.20-0309-non-reasoning' }),
  tts: new inference.TTS({ model: 'xai/tts-1', voice: 'carina' }),
  expressive: true,
  // ... vad, turnHandling
});

