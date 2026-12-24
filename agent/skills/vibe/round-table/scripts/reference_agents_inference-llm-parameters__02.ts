import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({
        model: "openai/gpt-5.3-chat-latest",
        provider: "openai",
        modelOptions: {
            temperature: 0.7,
            max_completion_tokens: 1000
        }
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

