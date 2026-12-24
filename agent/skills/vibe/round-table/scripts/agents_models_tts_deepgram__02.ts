import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "deepgram/aura-2",
        voice: "athena",
        language: "en"
    }),
    // ... stt, llm, vad, turnHandling, etc.
});

