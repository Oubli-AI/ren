import * as mistralai from '@livekit/agents-plugin-mistralai';

const session = new voice.AgentSession({
    tts: new mistralai.TTS({
    }),
    // ... llm, stt, etc.
});

