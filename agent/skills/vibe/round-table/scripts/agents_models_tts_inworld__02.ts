import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "inworld/inworld-tts-2",
        voice: "Ashley", 
        language: "en" 
    }),
    // ... llm, stt, vad, turnHandling, etc.
});

