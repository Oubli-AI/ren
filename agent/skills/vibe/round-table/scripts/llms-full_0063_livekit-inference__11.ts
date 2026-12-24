import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.LLM({ model: "google/gemma-4-31b-it" }),
});

