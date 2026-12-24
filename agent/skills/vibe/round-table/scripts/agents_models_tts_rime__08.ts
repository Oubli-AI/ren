import * as rime from '@livekit/agents-plugin-rime';

const session = new voice.AgentSession({
    tts: new rime.TTS({
      modelId: "coda",
      speaker: "celeste",
    }),
    // ... llm, tts, etc.
});

