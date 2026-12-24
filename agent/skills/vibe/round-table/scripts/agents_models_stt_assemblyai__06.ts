import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    turnHandling: {
        turnDetection: 'stt',
        endpointing: { minDelay: 0 },
    },
    stt: new inference.STT({
        model: 'assemblyai/assemblyai-stt-3-7-realtime-agent',
        modelOptions: {
            min_turn_silence: 100,
            max_turn_silence: 1000,
            vad_threshold: 0.3,
        },
    }),
    vad: new inference.VAD({ model: 'silero', activationThreshold: 0.3 }),
    // ... llm, tts, etc.
});

