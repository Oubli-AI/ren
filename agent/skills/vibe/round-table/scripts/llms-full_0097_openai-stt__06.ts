import { inference, voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const vad = new inference.VAD({ model: 'silero' });

const session = new voice.AgentSession({
    stt: new openai.STT({
        model: 'gpt-realtime-whisper',
        vad,
    }),
    // ... llm, tts, etc.
});

