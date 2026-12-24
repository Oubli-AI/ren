import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "fishaudio/s3-pro",
        voice: "v_RT5PsNhXvMaB",
    }),
    // ... llm, stt, etc.
});

