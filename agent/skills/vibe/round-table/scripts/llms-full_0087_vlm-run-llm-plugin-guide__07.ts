import { voice } from '@livekit/agents';
import * as vlmrun from '@livekit/agents-plugin-vlmrun';

const session = new voice.AgentSession({
  llm: new vlmrun.LLM(),
  connOptions: {
    llmConnOptions: { timeoutMs: 130_000 },
  },
  // ... tts, stt, vad, turnHandling, etc.
});

