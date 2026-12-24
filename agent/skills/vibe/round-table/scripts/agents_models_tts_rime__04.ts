import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "rime/coda:celeste",
    // ... tts, stt, vad, turnHandling, etc.
});

