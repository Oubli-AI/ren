import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: openai.LLM.withFireworks({
        model: "accounts/fireworks/models/llama-v3p3-70b-instruct",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

