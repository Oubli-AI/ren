import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "fishaudio/s3-pro",
        voice: "fa4c9eb3dccc4806b382b40d61c6b10a",
        language: "en",
    }),
    // ... llm, stt, etc.
})

