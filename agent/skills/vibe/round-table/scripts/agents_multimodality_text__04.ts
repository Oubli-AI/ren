import { voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... vad, stt, tts, llm, etc.
  useTtsAlignedTranscript: true, // default
});

