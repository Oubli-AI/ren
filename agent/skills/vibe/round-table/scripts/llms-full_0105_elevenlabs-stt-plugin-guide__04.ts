import { voice } from '@livekit/agents';
import * as elevenlabs from '@livekit/agents-plugin-elevenlabs';

const session = new voice.AgentSession({
    stt: new elevenlabs.STT({
      model: "scribe_v2_realtime",
    }),
    // ... llm, tts, etc.
});

