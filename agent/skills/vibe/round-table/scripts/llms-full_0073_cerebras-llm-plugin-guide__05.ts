import { LLM } from '@livekit/agents-plugin-cerebras';

const session = new voice.AgentSession({
    llm: new LLM({
        model: "llama3.1-8b",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

