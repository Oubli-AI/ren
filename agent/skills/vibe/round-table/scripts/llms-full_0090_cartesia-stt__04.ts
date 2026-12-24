import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    stt: "cartesia/ink-whisper:en",
    // ... tts, stt, vad, turnHandling, etc.
});

