import { voice } from '@livekit/agents';
import * as sarvam from '@livekit/agents-plugin-sarvam';

const session = new voice.AgentSession({
    stt: new sarvam.STT({
        languageCode: "en-IN",
        model: "saaras:v3",  // default
        mode: "transcribe",  // default
        highVadSensitivity: true,
    }),
    // ... llm, tts, etc.
});

