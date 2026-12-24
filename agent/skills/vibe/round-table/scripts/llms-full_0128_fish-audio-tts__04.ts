import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    tts: "fishaudio/s3-pro:b347db033a6549378b48d00acb0d06cd",
    // ... llm, stt, vad, turnHandling, etc.
});

