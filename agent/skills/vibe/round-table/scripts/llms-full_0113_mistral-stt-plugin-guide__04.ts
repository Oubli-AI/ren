import * as mistralai from '@livekit/agents-plugin-mistralai';

const session = new voice.AgentSession({
    stt: new mistralai.STT({
        model: "voxtral-mini-latest"
    }),
    // ... llm, tts, etc.
});

