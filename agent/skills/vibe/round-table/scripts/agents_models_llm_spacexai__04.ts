import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "xai/grok-4.3",
    // ... tts, stt, vad, turnHandling, etc.
});

