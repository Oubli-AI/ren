import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "xai/stt-2:en",
    // ... llm, tts, vad, turnHandling, etc.
});

