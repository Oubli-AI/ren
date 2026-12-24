import * as fishaudio from '@livekit/agents-plugin-fishaudio';

const session = new AgentSession({
    tts: new fishaudio.TTS({
        model: "s2.1-pro",
        voiceId: "933563129e564b19a115bedd57b7406a",
    }),
    // ... llm, stt, etc.
});

