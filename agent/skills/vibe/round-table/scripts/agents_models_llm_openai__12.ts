import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

// Chat Completions API (use openai.responses.LLM() for new projects)
const session = new voice.AgentSession({
    llm: new openai.LLM({ model: "gpt-4.1" }),
    // ... tts, stt, vad, turnHandling, etc.
});

