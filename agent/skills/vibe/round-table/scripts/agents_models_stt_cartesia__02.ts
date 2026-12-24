import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ 
        model: "cartesia/ink-whisper", 
        language: "en" 
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

