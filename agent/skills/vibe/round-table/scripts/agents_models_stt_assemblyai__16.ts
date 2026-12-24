import { voice } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new voice.AgentSession({
    turnHandling: {
        turnDetection: 'stt',
    },
    stt: new assemblyai.STT({
        speechModel: 'universal-streaming-english',
        endOfTurnConfidenceThreshold: 0.4,
        minTurnSilence: 400,
        maxTurnSilence: 1280,
    }),
    // ... llm, tts, etc.
});

