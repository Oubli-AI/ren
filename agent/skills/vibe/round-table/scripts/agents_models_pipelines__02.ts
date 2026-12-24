import { inference, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  stt: 'assemblyai/assemblyai-stt-3-7-realtime-agent',
  llm: 'google/gemma-4-31b-it',
  tts: 'fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a',
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
  },
});

