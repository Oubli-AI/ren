import * as rime from '@livekit/agents-plugin-rime';

const session = new voice.AgentSession({
    tts: new rime.TTS({
      modelId: "coda",
      speaker: "celeste",
      useWebsocket: true,
      segment: "bySentence",
    }),
    // ... llm, tts, etc.
});

