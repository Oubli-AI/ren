import * as google from '@livekit/agents-plugin-google';
import { voice } from '@livekit/agents';

const session = new voice.AgentSession({
    tts: new google.beta.TTS({
        model: 'gemini-3.8-flash-tts',
        voiceName: 'Zephyr',
        instructions: 'Speak in a friendly and engaging tone.',
    }),
    // ... llm, stt, etc.
});

