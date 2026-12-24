import { voice, inference } from '@livekit/agents';

function createCustomerServiceManager() {
  return voice.Agent.create({
    instructions: 'You are a customer service manager who can handle escalated issues.',
    tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'fa4c9eb3dccc4806b382b40d61c6b10a' }),
  });
}

