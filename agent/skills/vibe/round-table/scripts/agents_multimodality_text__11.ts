import { voice } from '@livekit/agents';

const session = new voice.AgentSession({
  stt: 'assemblyai/assemblyai-stt-3-7-realtime-agent',
  llm: 'google/gemma-4-31b-it',
  tts: 'cartesia/sonic-3',
  ttsTextTransforms: [
    'filter_emoji',
    'filter_markdown',
    voice.textTransforms.replace({
      'LiveKit': 'Lyve Kit',
      'API': 'A P I',
      'RTMP': 'R T M P',
    }),
  ],
});

