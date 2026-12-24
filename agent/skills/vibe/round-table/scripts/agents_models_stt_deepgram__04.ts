import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "deepgram/flux-general:en",
    // ... llm, tts, vad, turnHandling, etc.
});

