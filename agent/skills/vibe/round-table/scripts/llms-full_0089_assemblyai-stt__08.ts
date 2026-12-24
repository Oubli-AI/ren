import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    turnHandling: {
        turnDetection: 'stt',
    },
    stt: new inference.STT({
        model: 'assemblyai/universal-streaming',
        language: 'en',
    }),
    // ... llm, tts, etc.
});

