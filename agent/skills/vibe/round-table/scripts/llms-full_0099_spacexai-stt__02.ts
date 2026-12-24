import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "xai/stt-2",
        language: "en"
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

