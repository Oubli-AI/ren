import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({
        model: "openai/chat-latest",
        provider: "azure",
    }),
    // ... tts, stt, vad, turn_detection, etc.
});

