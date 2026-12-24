import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "fishaudio/s3-pro",
        voice: "b347db033a6549378b48d00acb0d06cd",
        language: "en",
        modelOptions: {
            speed: 1.5,
            volume: 1.2,
        }
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

