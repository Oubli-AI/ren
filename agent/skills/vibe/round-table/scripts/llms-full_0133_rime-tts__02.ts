import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "rime/coda",
        voice: "celeste",
        language: "en"
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

