import { inference, voice } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new voice.AgentSession({
    turnHandling: {
        turnDetection: 'stt',
        endpointing: { minDelay: 0 },
    },
    stt: new assemblyai.STT({
        speechModel: 'assemblyai-stt-3-7-realtime-agent',
        minTurnSilence: 100,
        maxTurnSilence: 1000,
        vadThreshold: 0.3,
    }),
    vad: new inference.VAD({ model: 'silero', activationThreshold: 0.3 }),
    // ... llm, tts, etc.
});

