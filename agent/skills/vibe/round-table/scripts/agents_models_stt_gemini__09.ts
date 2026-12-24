import { AgentSession } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new AgentSession({
  stt: new google.beta.GeminiSTT({
    model: 'gemini-transcribe-live-1',
  }),
  // ... llm, tts, etc.
});

