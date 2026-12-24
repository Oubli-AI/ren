import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "meta/muse-voice-transcribe-1.0:en",
    // ... llm, tts, vad, turnHandling, etc.
});

