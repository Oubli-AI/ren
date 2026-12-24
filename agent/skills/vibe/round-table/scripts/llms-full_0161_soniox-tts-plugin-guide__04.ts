import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   tts: new soniox.TTS(),
   // ... llm, stt, etc.
});

