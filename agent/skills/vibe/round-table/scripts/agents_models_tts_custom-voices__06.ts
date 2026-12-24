import { inference } from '@livekit/agents';

// Use with Cartesia
const ttsCartesia = new inference.TTS({
    model: "cartesia/sonic-3",
    voice: "v_RT5PsNhXvMaB",
});

// Use with Inworld
const ttsInworld = new inference.TTS({
    model: "inworld/inworld-tts-2",
    voice: "v_RT5PsNhXvMaB",
});

