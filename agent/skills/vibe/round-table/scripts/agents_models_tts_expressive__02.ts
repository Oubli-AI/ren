import { voice, inference } from '@livekit/agents';

const session = new voice.AgentSession({
  stt: new inference.STT({ model: 'assemblyai/assemblyai-stt-3-7-realtime-agent' }),
  llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
  tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'b347db033a6549378b48d00acb0d06cd' }),
  expressive: true,
  // ... vad, turnDetection
});

