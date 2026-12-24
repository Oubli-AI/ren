import { AgentSession } from '@livekit/agents';

const session = new AgentSession({
    // Use the best available model for Spanish
    stt: "auto:es",
})

