import { voice } from '@livekit/agents';
import * as meta from '@livekit/agents-plugin-meta';

const session = new voice.AgentSession({
    stt: new meta.STT({
        keywords: ['LiveKit', 'Muse'],
        languageBias: ['English'],
    }),
    // ... llm, tts, etc.
});

