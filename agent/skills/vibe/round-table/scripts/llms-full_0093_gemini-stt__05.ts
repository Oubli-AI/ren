import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "google/gemini-transcribe-live-1:en",
    // ... llm, tts, vad, turnHandling, etc.
});

