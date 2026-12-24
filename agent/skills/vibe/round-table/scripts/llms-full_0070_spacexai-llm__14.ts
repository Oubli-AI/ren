import { voice } from '@livekit/agents';
import * as anthropic from '@livekit/agents-plugin-anthropic';

const session = new voice.AgentSession({
    llm: new anthropic.LLM({
        model: "claude-sonnet-4-6",
        temperature: 0.8,
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

