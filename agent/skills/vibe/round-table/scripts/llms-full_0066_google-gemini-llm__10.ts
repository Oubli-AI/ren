import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const session = new voice.AgentSession({
    llm: new google.LLM({
        model: "gemini-3-flash-preview",
        thinkingConfig: {
            thinkingLevel: "medium",
        },
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

