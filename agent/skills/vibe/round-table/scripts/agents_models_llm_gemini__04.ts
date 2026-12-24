import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "google/gemini-4-neon",
    // ... tts, stt, vad, turnHandling, etc.
});

