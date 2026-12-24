import { AgentSession } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import * as cartesia from '@livekit/agents-plugin-cartesia';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new AgentSession({
    llm: new openai.responses.LLM({ model: "gpt-5.3-chat-latest" }),
    tts: new cartesia.TTS({ model: "sonic-3", voice: "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc" }),
    stt: new assemblyai.STT({ language: "en" }),
});

