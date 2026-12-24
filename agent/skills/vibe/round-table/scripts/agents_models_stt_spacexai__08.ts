import * as xai from '@livekit/agents-plugin-xai';

const session = new voice.AgentSession({
    stt: new xai.STT({
        language: "en",
    }),
    // ... llm, tts, etc.
});

