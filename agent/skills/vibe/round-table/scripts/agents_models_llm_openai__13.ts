import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
    llm: new openai.responses.LLM({
        model: 'gpt-4.1',
        // Connects to wss://your-gateway.example.com/v1/responses?model=gpt-4.1
        baseURL: 'https://your-gateway.example.com/v1',
        apiKey: process.env.GATEWAY_API_KEY,
    }),
    // ... tts, stt, vad, turnHandling, etc.
});

