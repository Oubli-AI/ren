import * as mistralai from '@livekit/agents-plugin-mistralai';

const session = new voice.AgentSession({
    llm: new mistralai.LLM({
        model: "mistral-medium-latest",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

