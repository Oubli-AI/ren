import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    llm: "deepseek-ai/deepseek-v4.1-flash-1017",
    // ... tts, stt, vad, turnHandling, etc.
});

