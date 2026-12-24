import { voice } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';
import * as silero from '@livekit/agents-plugin-silero';

const session = new voice.AgentSession({
    stt: new assemblyai.STT({
        speechModel: 'assemblyai-stt-3-7-realtime-agent',
        minTurnSilence: 100,
        maxTurnSilence: 1000,
        vadThreshold: 0.3,
    }),
    vad: await silero.VAD.load({ activationThreshold: 0.3 }),
    // ... llm, tts, etc.
});

