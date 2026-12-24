import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    stt: openai.STT.withGroq({
        model: 'whisper-large-v3-turbo',
    }),
    // ... tts, llm, vad, turnHandling, etc.
});

