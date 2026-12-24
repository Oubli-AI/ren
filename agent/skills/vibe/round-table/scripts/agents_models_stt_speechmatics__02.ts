import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: "speechmatics/linden-1",
        language: "en"
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

