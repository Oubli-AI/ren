import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    llm: new inference.DuplexModel({ model: "openai/gpt-live-1" }),
});

