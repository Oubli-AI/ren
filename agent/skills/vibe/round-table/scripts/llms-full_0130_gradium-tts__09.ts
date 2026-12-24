import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
    tts: new inference.TTS({
        model: "gradium/default",
        voice: "4SZHfMpw-p46Ywgs",
        modelOptions: {
            rewrite_rules: "en",
        },
    }),
    // ... llm, stt, vad, turnHandling, etc.
});

