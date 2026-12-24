import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: openai.LLM.withPerplexity({
        model: "sonar-pro",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

