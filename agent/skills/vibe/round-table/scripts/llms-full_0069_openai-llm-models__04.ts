import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "openai/chat-latest",
    // ... tts, stt, vad, turnHandling, etc.
});

