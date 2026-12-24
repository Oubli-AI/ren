import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const stt = new assemblyai.STT({
    speechModel: 'assemblyai-stt-3-7-realtime-agent',
    agentContext: "Hi! Thanks for calling Acme. How can I help today?",
    previousContextNTurns: 3,
});

// After each agent reply, update the context for the next user turn.
stt.updateOptions({ agentContext: "Sure, what's the email on the account?" });

