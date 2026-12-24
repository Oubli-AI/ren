import * as deepgram from '@livekit/agents-plugin-deepgram';

const session = new voice.AgentSession({
    stt: new deepgram.STT({
        model: "nova-3",
        language: "en",
    }),
    // ... llm, tts, etc.
});

