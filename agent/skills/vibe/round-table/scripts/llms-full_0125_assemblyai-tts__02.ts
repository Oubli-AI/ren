import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "assemblyai/assemblyai-tts-1-1",
        voice: "aai-montgomery",
        language: "en"
    }),
    // ... llm, stt, vad, turnHandling, etc.
});

