import { inference, tts } from '@livekit/agents';

const inferenceTts = new inference.TTS({
  model: 'fishaudio/s3-pro',
  voice: 'fa4c9eb3dccc4806b382b40d61c6b10a',
  fallback: ['rime/coda:celeste'],
});

inferenceTts.on('fallback_activated', (event: tts.FallbackActivatedEvent) => {
  console.log(`Fallback to ${event.provider}/${event.model}, cause: ${event.cause}`);
});

