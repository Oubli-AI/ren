import * as deepgram from '@livekit/agents-plugin-deepgram';

const session = new voice.AgentSession({
    tts: new deepgram.TTS({
        model: "aura-2-asteria-en",
    }),
    // ... llm, stt, etc.
});

