import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    stt: new inference.STT({
        model: 'soniox/stt-rt-v6',
        language: 'multi',
        modelOptions: { context: { terms: ['LiveKit', 'Soniox'] } },
    }),
});

