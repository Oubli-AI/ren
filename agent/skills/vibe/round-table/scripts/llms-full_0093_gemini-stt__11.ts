import { AgentSession, inference } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new AgentSession({
  stt: new google.beta.GeminiSTT({
    model: 'gemini-transcribe-1',
  }),
  vad: new inference.VAD({ model: 'silero' }),
  // ... llm, tts, etc.
});

