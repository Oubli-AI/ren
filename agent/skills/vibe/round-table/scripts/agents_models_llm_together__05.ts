import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: openai.LLM.withTogether({
        model: "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

