import * as elevenlabs from '@livekit/agents-plugin-elevenlabs';

const session = new voice.AgentSession({
    tts: new elevenlabs.TTS({
      voiceId: "ODq5zmih8GrVes37Dizd",
      model: "eleven_multilingual_v2"
    }),
    // ... llm, stt, etc.
});

