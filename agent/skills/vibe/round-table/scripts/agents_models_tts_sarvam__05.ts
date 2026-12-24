import { voice } from '@livekit/agents';
import * as sarvam from '@livekit/agents-plugin-sarvam';

const session = new voice.AgentSession({
    tts: new sarvam.TTS({
        targetLanguageCode: "hi-IN",
        model: "bulbul:v3",
        speaker: "shubh",
        pace: 1.0,
        temperature: 0.6,
    }),
    // ... llm, stt, etc.
});

