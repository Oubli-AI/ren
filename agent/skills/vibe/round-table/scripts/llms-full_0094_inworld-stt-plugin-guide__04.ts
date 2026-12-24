import { voice } from '@livekit/agents';
import * as inworld from '@livekit/agents-plugin-inworld';

const session = new voice.AgentSession({
    stt: new inworld.STT({
        model: "inworld/inworld-stt-1",
        language: "en-US",
    }),
    // ... llm, tts, etc.
});

