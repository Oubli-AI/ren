import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({
        model: "meta/muse-spark-1.3",
        modelOptions: {
            reasoning_effort: "minimal",
            max_completion_tokens: 1024,
        },
    }),
    // ... stt, tts, vad, turnHandling, etc.
});

