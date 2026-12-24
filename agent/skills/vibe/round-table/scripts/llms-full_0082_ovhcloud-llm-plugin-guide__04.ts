import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: openai.LLM.withOVHcloud({
        model: "gpt-oss-120b",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

