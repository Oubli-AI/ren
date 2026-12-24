import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "xai/tts-1:ara",
    // ... llm, stt, vad, turnHandling, etc.
});

