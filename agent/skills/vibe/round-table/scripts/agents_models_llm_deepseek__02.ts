import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({
        model: "deepseek-ai/deepseek-v4.1-flash-1017",
        modelOptions: {
            max_tokens: 1000
        }
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

