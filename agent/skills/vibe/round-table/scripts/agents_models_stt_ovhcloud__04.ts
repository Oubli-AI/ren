import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    stt: openai.STT.withOVHcloud({
        model: 'whisper-large-v3-turbo',
        language: 'en',
    }),
    // ... tts, llm, vad, turnHandling, etc.
});

