import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "moonshotai/kimi-k2.6",
    // ... tts, stt, vad, turnHandling, etc.
});

