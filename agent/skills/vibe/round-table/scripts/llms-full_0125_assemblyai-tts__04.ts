import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "assemblyai/assemblyai-tts-1-1:aai-montgomery",
    // ... llm, stt, vad, turnHandling, etc.
});

