import { voice } from '@livekit/agents';
import * as speechify from '@livekit/agents-plugin-speechify';

const session = new voice.AgentSession({
   tts: new speechify.TTS({
      model: 'simba-3.5',
      voiceId: 'dominic_32',
   }),
   // ... llm, stt, etc.
});

