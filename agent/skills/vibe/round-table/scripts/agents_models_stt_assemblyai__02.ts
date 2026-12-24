import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({ 
        model: "assemblyai/assemblyai-stt-3-7-realtime-agent", 
        language: "en" 
    }),
    // ... llm, tts, vad, turnHandling, etc.
});

