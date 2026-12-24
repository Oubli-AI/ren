import { inference, voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import * as silero from '@livekit/agents-plugin-silero';

const session = new voice.AgentSession({
  // turn off the model's server-side turn detection so the agent drives turn-taking
  llm: new openai.realtime.RealtimeModel({ turnDetection: null }),
  vad: await silero.VAD.load(),
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
  },
  // ... tts, etc.
});

