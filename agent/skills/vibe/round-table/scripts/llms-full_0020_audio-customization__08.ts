import { voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... stt, llm, tts, etc.
  ttsTextTransforms: [
    'filter_emoji',
    'filter_markdown',
    voice.textTransforms.replace({
      'LiveKit': 'Live Kit',
      'API': 'A P I',
      'SQL': 'sequel',
      'kubectl': 'kube control',
      'nginx': 'engine x',
    }),
  ],
});

