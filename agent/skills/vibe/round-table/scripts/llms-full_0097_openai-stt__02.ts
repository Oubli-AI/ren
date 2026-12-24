import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "openai/gpt-live-transcribe",
        language: "en",
        sampleRate: 24000
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

