import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
    llm: new google.LLM({
        model: "gemini-4-neon",
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

