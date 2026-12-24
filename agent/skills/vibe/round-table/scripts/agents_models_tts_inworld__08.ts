import * as inworld from '@livekit/agents-plugin-inworld';

const session = new voice.AgentSession({
    tts: new inworld.TTS({
        model: "inworld-tts-2",
        voice: "Ashley",
    }),
    // ... llm, stt, etc.
});

