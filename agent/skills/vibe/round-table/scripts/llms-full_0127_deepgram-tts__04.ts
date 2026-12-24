import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "deepgram/aura-2:athena",
    // ... stt, llm, vad, turnHandling, etc.
});

