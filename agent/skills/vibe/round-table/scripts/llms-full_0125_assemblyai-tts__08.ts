import { AgentSession } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new AgentSession({
    tts: new assemblyai.TTS({
        model: "assemblyai-tts-1-1",
        voice: "aai-montgomery",
    }),
    // ... llm, stt, etc.
});

