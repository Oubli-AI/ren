import { AgentSession, inference } from '@livekit/agents';
const session = new AgentSession({
    tts: new inference.TTS({
        model: "xai/tts-1",
        voice: "ara",
    }),
    // ... stt, llm, vad, turnHandling, etc.
});

