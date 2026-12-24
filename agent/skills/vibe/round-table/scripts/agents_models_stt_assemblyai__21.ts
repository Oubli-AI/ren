import { inference } from '@livekit/agents';

const stt = new inference.STT({
    model: 'assemblyai/assemblyai-stt-3-7-realtime-agent',
    modelOptions: {
        agent_context: "Hi! Thanks for calling Acme. How can I help today?",
        previous_context_n_turns: 3,
    },
});

