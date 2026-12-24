import { voice } from '@livekit/agents';
import * as vlmrun from '@livekit/agents-plugin-vlmrun';

const session = new voice.AgentSession({
  llm: new vlmrun.LLM({
    model: 'qwen/qwen3.8-27b',
  }),
  // ... tts, stt, vad, turnHandling, etc.
});

