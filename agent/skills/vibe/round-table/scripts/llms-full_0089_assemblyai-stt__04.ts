import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "assemblyai/assemblyai-stt-3-7-realtime-agent:en",
    // ... llm, tts, vad, turnHandling, etc.
});

