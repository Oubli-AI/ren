import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "meta/muse-voice-transcribe-1.0",
        language: "en",
        modelOptions: {
            keywords: ["LiveKit", "Muse"],
        },
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

