import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: 'deepgram/nova-3',
        language: 'en',
        modelOptions: { diarize: true },
    }),
    // ... llm, tts, etc.
});

