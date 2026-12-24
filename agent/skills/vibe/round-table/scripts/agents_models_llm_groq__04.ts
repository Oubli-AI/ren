import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: openai.LLM.withGroq({
        model: "llama-3.3-70b-versatile"
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

